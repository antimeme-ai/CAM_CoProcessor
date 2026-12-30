"""A decision receives numerical features from released results only."""

from __future__ import annotations

import math
from collections.abc import Iterator
from dataclasses import dataclass

from . import chord, clock, source

# Number of predictors at each information boundary.
K, T, L, P, Q = 8, 23, 25, 29, 31


def seconds(t: int) -> float:
    return math.log1p(t / clock.SEC)


def notice(result: clock.Offer) -> tuple[float, ...]:
    if not result.ages:
        return (0.0,) * 6
    return (
        1.0,
        float(result.offered),
        seconds(result.duration),
        *map(seconds, result.ages),
    )


@dataclass(frozen=True, slots=True)
class History:
    """No absolute times, calendar or identity fields."""

    timing: tuple[float, ...]
    laser: float | None
    plate: float | None

    def __post_init__(self):
        if len(self.timing) != T or not all(math.isfinite(x) for x in self.timing):
            raise ValueError("timing features")
        for value in (self.laser, self.plate):
            if value is not None:
                chord.finite(value)

    @property
    def forced(self) -> bool:
        return self.laser is None

    @property
    def eligible(self) -> bool:
        return not self.forced and self.plate is not None and bool(self.timing[T - 1])

    @property
    def cadence(self) -> bool:
        return bool(self.timing[6])

    def features(self, n: int, x: float | None = None) -> tuple[float, ...]:
        if n not in (K, T, L, P, Q) or (n == Q) != (x is not None):
            raise ValueError("forecast information boundary")
        if n <= T:
            return self.timing[:n]
        if self.laser is None:
            raise ValueError("verification is compulsory")
        z = (*self.timing, self.laser, abs(self.laser))
        if n == L:
            return z
        p = 0.0 if self.plate is None else self.plate
        z += (float(self.plate is not None), p, abs(p), float(self.eligible))
        if n == P:
            return z
        if not self.eligible:
            raise ValueError("ineligible new indication")
        return (*z, chord.finite(x), abs(x))


@dataclass(frozen=True, slots=True)
class Session:
    trigger: clock.Event
    access: clock.Access
    old: chord.Reading
    first: chord.Reading
    history: History


def timing(z: clock.Event, g: clock.Access) -> tuple[float, ...]:
    return (
        seconds(z.gap),
        seconds(z.previous),
        seconds(z.elapsed),
        float(z.previous > 0),
        math.log1p(z.visit.order // 2),
        math.log1p(z.since),
        float(z.since < 3),
        math.log(z.gap / z.previous) if z.previous else 0.0,
        *notice(g.before),
        *notice(g.after),
        float(g.distinct),
        float(g.sequenced),
        float(g.possible),
    )


@dataclass(frozen=True, slots=True)
class Notice:
    event: clock.Event
    offer: clock.Offer


def sessions(
    data: source.Archive,
    rule: clock.Setting,
    months: tuple[int, ...],
    audit: list[Notice],
) -> Iterator[Session]:
    if not set(months).issubset(data.months):
        raise PermissionError("visits outside the source scope")
    steps = clock.events(data, (v for v in data.book.visits if v.month in months))
    a = None
    for z in steps:
        line = Notice(z, clock.offer(data, data.book.stems, z.now, rule))
        audit.append(line)
        if not z.visit.pair:
            continue
        if not z.visit.order % 2:
            a = line
            continue
        if a is None:
            raise ValueError("missing first visit")
        g = clock.pair_access(data, a.event, z, a.offer, line.offer, rule)
        old = data.tracker(a.event.visit.index) if g.delivered else chord.WITHHELD
        first = data.scan(g.before.scan) if g.before.offered else chord.WITHHELD
        observed = History(timing(z, g), old.ppm, first.ppm)
        yield Session(z, g, old, first, observed)
        a = None
    if a is not None:
        raise ValueError("incomplete visit pair")


@dataclass(frozen=True, slots=True)
class Purchase:
    charged: bool
    result: chord.Reading
    value: float | None


def buy(data: source.Archive, s: Session, wanted: bool) -> Purchase:
    if not wanted:
        return Purchase(False, chord.WITHHELD, None)
    if not s.history.eligible or not s.access.possible or not s.first.valid:
        raise ValueError("purchase unavailable")
    reading = data.scan(s.access.after.scan)
    x = chord.finite(reading.ppm - s.first.ppm) if reading.valid else None
    return Purchase(True, reading, x)


@dataclass(frozen=True, slots=True)
class Example:
    run: int
    month: int
    history: History
    x: float | None
    y: float | None


@dataclass(frozen=True, slots=True)
class Lesson:
    example: Example
    receipt: Purchase
    target: chord.Reading


def lesson(data: source.Archive, s: Session) -> Lesson:
    v = s.trigger.visit
    if (
        data.scope != source.Scope.EARLIER
        or v.month not in clock.FIT
        or not 1 <= v.index <= len(data.book.visits)
        or v != data.book.visits[v.index - 1]
        or not v.pair
        or not v.order % 2
    ):
        raise PermissionError("training requires earlier pairs")
    value = buy(data, s, s.history.eligible)
    target = data.tracker(v.index)
    y = chord.finite(target.ppm - s.old.ppm) if s.old.valid and target.valid else None
    return Lesson(Example(v.run, v.month, s.history, value.value, y), value, target)


def training(data: source.Archive, s: Session) -> Example:
    return lesson(data, s).example
