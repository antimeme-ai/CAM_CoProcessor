"""Learn price rows. A forecast may project through the fitting distribution only."""

from dataclasses import dataclass

import numpy as np

from .data import CHARGE, MAX_COST, require


@dataclass(frozen=True)
class Rows:
    n: np.ndarray
    h: np.ndarray

    def __post_init__(self):
        require(
            self.n.ndim == 1 and self.h.shape == (len(self.n), 12), "price dimensions"
        )
        require(
            self.n.dtype.kind in "iu" and self.h.dtype.kind in "iu", "integer prices"
        )
        # Bounds keep every cross product and projection in signed int64.
        require(np.all((0 <= self.n) & (self.n <= 1_000_000)), "price denominator")
        object.__setattr__(self, "n", self.n.astype(np.int64))
        object.__setattr__(self, "h", self.h.astype(np.int64))
        require(
            np.all((0 <= self.h) & (self.h <= self.n[:, None] * MAX_COST)), "price sums"
        )

    @property
    def active(self):
        return self.n > 0

    @classmethod
    def single(cls, loss):
        return cls(np.ones(len(loss), np.int64), loss)

    @classmethod
    def mean(cls, loss):
        return cls(np.array([len(loss)]), loss.sum(axis=0, keepdims=True))

    def pooled(self, loss):
        """Refitted rule uses the overall fitting mean on an absent code."""
        return Rows(
            np.where(self.active, self.n, len(loss)),
            np.where(self.active[:, None], self.h, loss.sum(axis=0)),
        )


PUBLISHED = Rows(
    np.array([96, 60, 524, 8, 36, 72, 104]),
    np.array(
        [
            [192, 0, 192, 192, 192, 384, 192, 0, 240, 384, 576, 768],
            [0, 0, 120, 120, 120, 240, 120, 0, 120, 240, 360, 480],
            [154, 30, 344, 344, 248, 658, 244, 12, 276, 510, 982, 1386],
            [0, 0, 8, 8, 16, 24, 16, 0, 16, 32, 40, 52],
            [72, 36, 72, 72, 72, 144, 72, 36, 108, 144, 216, 288],
            [88, 12, 0, 0, 0, 88, 0, 12, 12, 24, 184, 264],
            [0, 0, 200, 200, 16, 216, 0, 0, 16, 16, 216, 420],
        ]
    ),
)


class Projection:
    """Precompute the consequences of each code on one distribution of As."""

    def __init__(self, menu, rows):
        self.active = rows.active
        require(np.any(self.active), "empty dictionary")
        choices = menu.select(rows)[:, self.active]
        self.c = np.zeros(len(rows.n), np.int64)
        self.u = np.zeros((len(rows.n), 12), np.int64)
        self.c[self.active] = np.take_along_axis(menu.r, choices, axis=1).sum(axis=0)
        self.u[self.active] = CHARGE[choices].sum(axis=0)

    def scores(self, h, n=None):
        """Exclude inactive offers even if every active score is negative."""
        out = self.c - h @ self.u.T if n is None else n[:, None] * self.c - h @ self.u.T
        out[:, ~self.active] = np.iinfo(np.int64).min
        return out

    def select(self, forecast):
        require(np.all(forecast.active), "empty forecast")
        return self.scores(forecast.h, forecast.n).argmax(axis=1)


def refit(loss, assign, limit=7):
    require(
        assign.shape == (len(loss),) and np.all((assign >= 0) & (assign < limit)),
        "code range",
    )
    h = np.zeros((limit, 12), np.int64)
    np.add.at(h, assign, loss)
    return Rows(np.bincount(assign, minlength=limit), h)


@dataclass(frozen=True)
class Step:
    active: int
    assigned: int
    best: int
    changes: int
    ties: int


@dataclass(frozen=True)
class Fit:
    initial: Rows
    log: tuple[Step, ...]
    rows: Rows
    assign: np.ndarray

    @property
    def best(self):
        return self.log[-1].best


def initialize(menu, loss, start, limit, nested):
    n = np.zeros(limit, np.int64)
    h = np.zeros((limit, 12), np.int64)

    def duplicate(denom, sums):
        return (n > 0) & np.all(n[:, None] * sums == denom * h, axis=1)

    for i in np.flatnonzero(start.active):
        if nested:
            k = i
        else:
            if duplicate(start.n[i], start.h[i]).any():
                continue
            k = int(np.count_nonzero(n))
        require(k < limit, "too many initial prices")
        n[k] = start.n[i]
        h[k] = start.h[i]
    if nested:
        require(limit == len(start.n) + 1, "nested extension adds one code")
        vacant = [limit - 1]
    else:
        vacant = np.flatnonzero(n == 0).tolist()
    if vacant:
        exact = menu.values(loss).sum(axis=0)
        for k in vacant:
            p = Projection(menu, Rows(n, h))
            regret = exact - p.scores(loss).max(axis=1)
            require(np.all(regret >= 0), "projection exceeds privileged optimum")
            for j in np.flatnonzero(n):
                regret[np.all(n[j] * loss == h[j], axis=1)] = -1
            if regret.max() < 0:
                break
            n[k], h[k] = 1, loss[regret.argmax()]
    return Rows(n, h)


def fit(menu, loss, start, limit, incumbent=None, passes=20):
    """Report assigned value and best active value after each mean update."""
    initial = rows = initialize(menu, loss, start, limit, incumbent is not None)
    a = np.full(len(loss), -1, np.int64) if incumbent is None else incumbent.copy()
    i = np.arange(len(loss))
    log = []
    scores = Projection(menu, rows).scores(loss)

    def record(changes):
        best = scores.max(axis=1)
        ties = np.count_nonzero((scores == best[:, None]).sum(axis=1) > 1)
        valid = np.all(a >= 0)
        if valid:
            require(np.all(rows.active[a]), "inactive incumbent")
        assigned = int(scores[i, a].sum()) if valid else int(best.sum())
        step = Step(
            int(rows.active.sum()), assigned, int(best.sum()), changes, int(ties)
        )
        if log:
            require(step.assigned >= log[-1].best, "dictionary objective fell")
        log.append(step)

    record(0)
    for _ in range(passes):
        best = scores.argmax(axis=1)
        replace = (a < 0) | (scores[i, a] < scores[i, best])
        a = np.where(replace, best, a)
        rows = refit(loss, a, limit)
        scores = Projection(menu, rows).scores(loss)
        record(int(replace.sum()))
        if not replace.any():
            break
    return Fit(initial, tuple(log), rows, a)


@dataclass(frozen=True)
class Dictionary:
    rule: Rows
    seven: Fit
    independent: Fit
    nested: Fit

    @property
    def eight(self):
        return (
            self.nested
            if self.nested.best >= self.independent.best
            else self.independent
        )


def dictionary(menu, loss, group):
    start = refit(loss, group)
    seven = fit(menu, loss, start, 7)
    return Dictionary(
        start.pooled(loss),
        seven,
        fit(menu, loss, start, 8),
        fit(menu, loss, seven.rows, 8, seven.assign),
    )


def neighbors(x, loss, query):
    """Exact Manhattan distance and mean of all tied neighbors, before projection."""
    require(
        len(x) == len(loss) > 0 and x.shape[1:] == query.shape[1:], "neighbor inputs"
    )
    loss = np.asarray(loss, np.int64)
    x = x.reshape(len(x), -1).astype(np.int32)
    y = query.reshape(len(query), -1).astype(np.int32)
    n = np.empty(len(y), np.int64)
    h = np.empty((len(y), 12), np.int64)
    for start in range(0, len(y), 8):
        s = slice(start, start + 8)
        d = np.abs(x - y[s, None]).sum(axis=2)
        hit = d == d.min(axis=1, keepdims=True)
        n[s] = hit.sum(axis=1)
        h[s] = hit @ loss
    return Rows(n, h)


def targets(scores, active):
    """Scores centered across offers per B and scaled jointly on fitting only."""
    z = scores[:, active].astype(np.float64)
    z -= z.mean(axis=1, keepdims=True)
    rms = np.sqrt(np.mean(z**2))
    require(np.isfinite(rms) and rms > 0, "no learning contrast")
    y = np.zeros(scores.shape, np.float64)
    y[:, active] = z / rms
    return y, float(rms)


def rounded(prediction):
    require(np.isfinite(prediction).all(), "nonfinite forecast")
    h = np.rint(np.clip(prediction, 0.0, 1.0) * (1024 * MAX_COST)).astype(np.int64)
    return Rows(np.full(len(h), 1024, np.int64), h)
