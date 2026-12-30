"""Join issued decisions to both independent tracker prefixes, after publication."""

from __future__ import annotations

from collections import Counter, defaultdict
from collections.abc import Sequence
from dataclasses import dataclass
from pathlib import Path

from . import chord, clock, issue, learning, policy, source


@dataclass(frozen=True, slots=True)
class Change:
    anchor: chord.Status
    target: chord.Status
    y: float | None
    scale: float | None

    @classmethod
    def from_pair(cls, a: chord.Reading, b: chord.Reading):
        if not a.valid or not b.valid:
            return cls(a.code, b.code, None, None)
        return cls(a.code, b.code, chord.finite(b.ppm - a.ppm), chord.scale(a, b))


@dataclass(frozen=True, slots=True)
class Pair:
    visit: clock.Visit
    lower: Change
    upper: Change
    lags: tuple[int | None, ...]


def capture(data: source.Archive) -> dict[int, Pair]:
    if data.scope != source.Scope.SCORE:
        raise PermissionError("only score access includes the later tracker samples")
    book = {}
    for v in data.book.visits:
        if v.month not in clock.DEVELOP + clock.TEST or not v.order % 2:
            continue
        if not v.pair or v.pair in book:
            raise ValueError("ambiguous evaluation pair")
        indices = (v.index - 1, v.index)
        lower = Change.from_pair(*(data.tracker(j) for j in indices))
        upper = Change.from_pair(*(data.tracker(j, True) for j in indices))
        lags = []
        for j in indices:
            t = data.tracker_time(j, 36)
            if clock.ordered(t, 36):
                lags.extend((t[30] - t[5], t[35] - t[10]))
            else:
                lags.extend((None, None))
        book[v.pair] = Pair(v, lower, upper, tuple(lags))
    return book


@dataclass(frozen=True, slots=True)
class Trial:
    action: policy.Result
    pair: Pair

    @property
    def run(self) -> int:
        return self.pair.visit.run


@dataclass(frozen=True, slots=True)
class Record:
    trial: Trial
    value: Change
    choices: tuple[policy.Decision, ...]
    common: bool

    def scorable(self, k: int) -> bool:
        return self.value.y is not None or (
            self.value.target == chord.Status.VALUE and self.choices[k].verify
        )

    @property
    def run(self) -> int:
        return self.trial.run

    @property
    def action(self) -> policy.Result:
        return self.trial.action


def select(
    rows: Sequence[Trial], upper: bool, window: int, omit: int = 0, only: int = 0
) -> list[Record]:
    """Window zero combines test months. Window one combines development."""
    if window not in (0, 1, *clock.DEVELOP, *clock.TEST) or (omit and only):
        raise ValueError("invalid population")
    months = clock.TEST if window == 0 else clock.DEVELOP if window == 1 else (window,)
    group = []
    for r in rows:
        if (
            r.pair.visit.month not in months
            or r.run == omit
            or (only and r.run != only)
        ):
            continue
        a = r.action
        # The whole-month rotation contributes to each run total. Only an
        # actual deletion changes which indication a survivor would get.
        choices = (*a.choices[:20], a.choose(20, omit))
        value = r.pair.upper if upper else r.pair.lower
        common = value.y is not None if upper else value.target == chord.Status.VALUE
        group.append(Record(r, value, choices, common))
    return group


@dataclass(frozen=True, slots=True)
class Evaluation:
    grid: dict[tuple[int, int, int], list[Trial]]
    book: dict[int, Pair]
    runs: tuple[int, ...]
    longest: int


def join(study: issue.Campaign, book: dict[int, Pair]) -> Evaluation:
    grid = defaultdict(list)
    for setting, row in study.actions():
        v = row.session.trigger.visit
        pair = book.get(v.pair)
        if pair is None or pair.visit != v:
            raise ValueError("decision and evaluation calendars differ")
        if pair.lower.anchor != chord.Status.VALUE and not (
            row.session.history.forced and all(a.verify for a in row.choices)
        ):
            raise ValueError("unscorable carry on the lower anchor")
        if row.c not in learning.FEES or row.p not in policy.PRICES:
            raise ValueError("unexpected price")
        grid[setting, row.c, int(4 * row.p)].append(Trial(row, pair))
    if not grid:
        raise ValueError("no decisions")
    for setting in {j for j, c, p in grid}:
        for c in learning.FEES:
            for p in policy.PRICES:
                rows = grid[setting, c, int(4 * p)]
                if (
                    len(rows) != len(book)
                    or {r.pair.visit.pair for r in rows} != book.keys()
                ):
                    raise ValueError("incomplete or duplicated decisions")
    counts = Counter(r.visit.run for r in book.values() if r.visit.month in clock.TEST)
    runs = tuple(sorted(counts))
    if not runs:
        raise ValueError("no test schedule")
    return Evaluation(dict(grid), book, runs, max(runs, key=counts.get))


def evaluate(published: Path) -> Evaluation:
    study = issue.replay(published)
    with source.opened(source.Scope.SCORE) as data:
        return join(study, capture(data))
