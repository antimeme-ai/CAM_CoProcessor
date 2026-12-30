"""Announced scans and released time information. No site values are needed."""

from __future__ import annotations

from bisect import bisect_right
from calendar import timegm
from collections.abc import Iterable, Iterator
from dataclasses import dataclass
from datetime import datetime
from itertools import groupby, pairwise
from typing import Protocol

SEC = 1_000_000_000
LASER = "calibration-input-data-main/spinner/static/standstill/"
PLATE = "validation-input-data-main/probe-artifact/spinner/"
REFERENCE = (
    "validation-input-data-main/ball-plate-calibration/actual_measurement.parquet"
)
FIT = (202311, 202312, 202401, 202402)
DEVELOP = (202405, 202406)
TEST = (202407, 202408)
PILOT = (202311, 202406)


@dataclass(frozen=True, slots=True)
class Setting:
    shift: int
    plate: int
    tracker: int
    observed: bool = False


SETTINGS = (
    Setting(0, 120, 120),
    Setting(-60, 120, 120),
    Setting(60, 120, 120),
    Setting(-300, 120, 120),
    Setting(300, 120, 120),
    Setting(0, 600, 600),
    Setting(0, 900, 900),
    Setting(0, 736, 120),
    Setting(0, 120, 120, True),
)


@dataclass(frozen=True, slots=True)
class Label:
    name: str
    stamp: int
    month: int


@dataclass(frozen=True, slots=True)
class Visit:
    index: int
    month: int
    run: int
    order: int
    pair: int


@dataclass(frozen=True, slots=True)
class Inventory:
    tracks: tuple[Label, ...]
    plates: tuple[Label, ...]
    stems: tuple[int, ...]
    visits: tuple[Visit, ...]


def labels(names: Iterable[str], plate: bool) -> tuple[Label, ...]:
    prefix, fmt = (
        (PLATE, "%Y-%m-%dT%H-%M.parquet")
        if plate
        else (LASER, "%Y-%m-%d %H-%M-%S.parquet.gz")
    )
    entries = []
    for name in sorted(n for n in names if n.startswith(prefix) and n != prefix):
        if name == LASER + ".gitkeep":
            continue
        token = name[len(prefix) :]
        when = datetime.strptime(token, fmt)
        stamp = timegm(when.timetuple()) * SEC
        if when.strftime(fmt) != token or (entries and entries[-1].stamp >= stamp):
            raise ValueError("ambiguous time label")
        entries.append(Label(name, stamp, when.year * 100 + when.month))
    return tuple(entries)


def schedule(tracks: tuple[Label, ...]) -> tuple[Visit, ...]:
    # Pair by stems within each month. The cadence rule does not get the
    # calendar's pair membership or the final order of the run as a feature.
    run = pair = 0
    rows = []
    for month, block in groupby(tracks, key=lambda t: t.month):
        items = tuple(block)
        breaks = (
            [0]
            + [
                j
                for j in range(1, len(items))
                if items[j].stamp - items[j - 1].stamp > 10800 * SEC
            ]
            + [len(items)]
        )
        for a, b in pairwise(breaks):
            run += 1
            n = b - a
            for order in range(n):
                number = pair + order // 2 + 1 if order < 2 * (n // 2) else 0
                rows.append(Visit(len(rows) + 1, month, run, order, number))
            pair += n // 2
    return tuple(rows)


def inventory(laser: Iterable[str], probe: Iterable[str]) -> Inventory:
    """Check the calendar structure. The corpus reader binds the exact filenames by verifying both archives."""
    tracks, plates = labels(laser, False), labels(probe, True)
    visits = schedule(tracks)
    counts = tuple(
        sum(v.order % 2 for v in visits if v.month == month)
        for month in (*FIT, *DEVELOP, *TEST)
    )
    if (len(tracks), len(plates)) != (727, 2875) or counts != (
        22,
        53,
        57,
        66,
        3,
        9,
        67,
        61,
    ):
        raise ValueError("unexpected acquisition schedule")
    return Inventory(tracks, plates, tuple(p.stamp for p in plates), visits)


class Times(Protocol):
    def tracker_time(self, index: int, length: int) -> tuple[int | None, ...]: ...
    def scan_time(self, index: int) -> tuple[int | None, ...]: ...


@dataclass(frozen=True, slots=True)
class Event:
    visit: Visit
    now: int
    elapsed: int
    previous: int
    gap: int
    since: int


def ordered(stamps: tuple[int | None, ...], n: int) -> bool:
    return (
        len(stamps) == n
        and all(type(t) is int and -(2**63) < t < 2**63 for t in stamps)
        and all(t < u for t, u in pairwise(stamps))
    )


def events(reader: Times, visits: Iterable[Visit]) -> Iterator[Event]:
    old = origin = None
    run = gap = since = 0
    last = None
    for v in visits:
        if v.run == run and (
            last is None or v.order != last.order + 1 or v.index != last.index + 1
        ):
            raise ValueError("missing or reordered visit within a run")
        if v.run < run:
            raise ValueError("reordered runs")
        last = v
        times = reader.tracker_time(v.index, 1)
        if not ordered(times, 1):
            raise ValueError("missing tracker trigger")
        now = times[0]
        if old is not None and now <= old:
            raise ValueError("tracker trigger order")
        if v.run != run:
            if v.order:
                raise ValueError("incomplete start of run")
            run, origin, since, previous, gap = v.run, now, 0, 0, 0
        else:
            previous, gap = gap, now - old
            if previous and 4 * abs(gap - previous) > previous:
                since = 0
        yield Event(v, now, now - origin, previous, gap, since)
        if v.order % 2:
            since += 1
        old = now


@dataclass(frozen=True, slots=True)
class Offer:
    """The service keeps the index and announcement audit private."""

    scan: int = 0
    ages: tuple[int, int, int] | None = None
    future: bool = False

    @property
    def offered(self) -> bool:
        return self.ages is not None and self.ages[2] <= 5400 * SEC

    @property
    def duration(self) -> int:
        return self.ages[0] - self.ages[2] if self.ages else 0


def offer(reader: Times, stems: tuple[int, ...], trigger: int, rule: Setting) -> Offer:
    # Work in the plate clock until subtraction. Shifting that clock forward
    # is equivalent to moving the tracker trigger back by the same amount.
    now = trigger - rule.shift * SEC
    scan = bisect_right(stems, now)
    while scan:
        times = reader.scan_time(scan)
        first = times[0] if times else None
        future = first is not None and first > now
        if rule.observed and (first is None or future):
            scan -= 1
            continue
        if (
            not ordered(times, 25)
            or first < stems[scan - 1]
            or times[-1] + rule.plate * SEC > now
        ):
            return Offer(scan, None, future)
        return Offer(scan, (now - first, now - times[20], now - times[-1]))
    return Offer()


@dataclass(frozen=True, slots=True)
class Access:
    before: Offer
    after: Offer
    delivered: bool
    sequenced: bool

    @property
    def distinct(self) -> bool:
        return (
            self.before.ages is not None
            and self.after.ages is not None
            and self.before.scan != self.after.scan
        )

    @property
    def possible(self) -> bool:
        return (
            self.delivered
            and self.before.offered
            and self.after.offered
            and self.distinct
            and self.sequenced
        )


def access(
    reader: Times, stems: tuple[int, ...], a: Event, b: Event, rule: Setting
) -> Access:
    before = offer(reader, stems, a.now, rule)
    after = offer(reader, stems, b.now, rule)
    return pair_access(reader, a, b, before, after, rule)


def pair_access(
    reader: Times, a: Event, b: Event, before: Offer, after: Offer, rule: Setting
) -> Access:
    if (
        not a.visit.pair
        or a.visit.pair != b.visit.pair
        or a.visit.run != b.visit.run
        or a.visit.order % 2
        or a.visit.index + 1 != b.visit.index
        or a.now >= b.now
    ):
        raise ValueError("events do not form a pair")
    stamps = reader.tracker_time(a.visit.index, 11)
    if not ordered(stamps, 11) or stamps[0] != a.now:
        return Access(before, after, False, False)
    delivery = stamps[-1] + rule.tracker * SEC
    if delivery > b.now:
        return Access(before, after, False, False)
    in_order = bool(before.ages and after.ages and delivery < b.now - after.ages[0])
    return Access(before, after, True, in_order)
