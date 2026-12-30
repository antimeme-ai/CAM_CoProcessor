"""Estimate carrying risk and the gross saving from an additional reading."""

from __future__ import annotations

import math
from collections.abc import Sequence
from dataclasses import dataclass
from fractions import Fraction

import numpy as np

from . import chord, clock
from .inputs import Example, History, K, L, P, Q, T

FEES = (1, 3, 5)
ZERO = (0.0, 0.0, 0.0)


@dataclass(frozen=True, slots=True)
class Ridge:
    n: int
    mean: np.ndarray
    correction: np.ndarray
    scale: np.ndarray
    keep: np.ndarray
    center: np.ndarray
    intercept: np.ndarray
    coefficients: np.ndarray

    def transform(self, row) -> np.ndarray:
        a = np.asarray(row, dtype=np.float64)
        if a.shape != self.mean.shape or not np.isfinite(a).all():
            raise ValueError("invalid predictor row")
        k = self.keep
        with np.errstate(over="raise", invalid="raise"):
            values = (
                np.clip(
                    (a[k] - self.mean[k] - self.correction[k]) / self.scale[k],
                    -4.0,
                    4.0,
                )
                - self.center
            )
        return values

    def __call__(self, row) -> np.ndarray:
        with np.errstate(over="raise", invalid="raise"):
            result = self.intercept + self.transform(row) @ self.coefficients
        if not np.isfinite(result).all():
            raise ValueError("invalid prediction")
        return result

    def knots(self, j: int) -> tuple[float, ...]:
        if not self.keep[j]:
            return ()
        return tuple(
            math.fsum((self.mean[j], self.correction[j], d * self.scale[j]))
            for d in (-4.0, 4.0)
        )


def _columns(x: np.ndarray) -> np.ndarray:
    return np.array([math.fsum(column) / len(x) for column in x.T], dtype=np.float64)


def ridge(design, targets) -> Ridge:
    x = np.asarray(design, dtype=np.float64)
    y = np.asarray(targets, dtype=np.float64)
    if (
        x.ndim != 2
        or y.ndim != 2
        or not x.size
        or not y.size
        or len(x) != len(y)
        or not np.isfinite(x).all()
        or not np.isfinite(y).all()
    ):
        raise ValueError("invalid regression material")
    with np.errstate(over="raise", invalid="raise"):
        # A rounded mean can miss the whole spread of a nearly constant
        # input. Preserve the small correction in the query transform too.
        mean = _columns(x)
        delta = x - mean
        correction = _columns(delta)
        delta -= correction
        scale = np.sqrt(_columns(delta**2))
        keep = scale > 1.0e-12
        z = np.clip(delta[:, keep] / scale[keep], -4.0, 4.0)
        center = _columns(z)
        z -= center
        intercept = _columns(y)
        system = z.T @ z + 16.0 * np.eye(z.shape[1])
        rhs = z.T @ (y - intercept)
        coefficients = np.linalg.solve(system, rhs) if z.shape[1] else rhs
    if not np.isfinite(coefficients).all():
        raise ValueError("invalid regression")
    return Ridge(len(x), mean, correction, scale, keep, center, intercept, coefficients)


@dataclass(frozen=True, slots=True)
class Forecast:
    risk: float
    signed: float

    @classmethod
    def from_values(cls, values):
        return cls(
            max(0.0, chord.finite(float(values[0]))), chord.finite(float(values[1]))
        )


def _slope(rows: Sequence[Example]) -> float | None:
    denom = chord.finite(math.fsum(row.x * row.x for row in rows))
    if denom == 0.0:
        return None
    return chord.finite(math.fsum(row.x * row.y for row in rows) / denom)


def _estimate(rows: Sequence[Example], n: int) -> Ridge | None:
    if not rows:
        return None
    x = [r.history.features(n, r.x if n == Q else None) for r in rows]
    return ridge(x, [(abs(r.y), r.y) for r in rows])


def _forecast(model: Ridge | None, h: History, x: float | None = None) -> Forecast:
    if model is None:
        return Forecast(0.0, 0.0)
    return Forecast.from_values(model(h.features(len(model.mean), x)))


@dataclass(frozen=True, slots=True)
class Measures:
    typical: Forecast
    better_constant: tuple[bool, ...]
    unpaid: tuple[Ridge | None, ...]
    before: Ridge | None
    fresh: Ridge | None
    slope: float | None
    november: float | None

    def base(self, h: History) -> tuple[Forecast, ...]:
        return self.typical, *(_forecast(m, h) for m in self.unpaid)

    def matched(self, h: History) -> Forecast:
        return _forecast(
            self.before if h.eligible and self.before is not None else self.unpaid[-1],
            h,
        )

    def after(self, h: History, x: float | None) -> Forecast:
        if x is not None and not h.eligible:
            raise ValueError("unavailable input")
        if self.fresh is None or x is None:
            return self.matched(h)
        return _forecast(self.fresh, h, x)


def _measure(valid: Sequence[Example]) -> Measures:
    paired = [r for r in valid if r.x is not None]
    count = len(valid)
    typical = (
        Forecast.from_values(
            (
                math.fsum(abs(r.y) for r in valid) / count,
                math.fsum(r.y for r in valid) / count,
            )
        )
        if count
        else Forecast(0.0, 0.0)
    )
    total = sum(Fraction(float(abs(r.y))) for r in valid)
    return Measures(
        typical,
        tuple(total > count * c for c in FEES),
        tuple(_estimate(valid, n) for n in (K, T, L, P)),
        _estimate(paired, P),
        _estimate(paired, Q),
        _slope(paired),
        _slope([r for r in paired if r.month == 202311]),
    )


@dataclass(frozen=True, slots=True)
class Fold:
    run: int
    matched: Forecast
    informed: Forecast
    disagreements: tuple[int, ...]
    gain: tuple[float, ...]


def _held(model: Measures, r: Example) -> Fold:
    before = model.matched(r.history)
    after = model.after(r.history, r.x)
    changes = tuple(int(after.risk > c) - int(before.risk > c) for c in FEES)
    gains = tuple(d * (abs(r.y) - c) for d, c in zip(changes, FEES, strict=True))
    return Fold(r.run, before, after, tuple(abs(d) for d in changes), gains)


@dataclass(frozen=True, slots=True)
class Fit:
    measures: Measures
    folds: tuple[Fold, ...]
    selector: Ridge | None
    mean_gain: tuple[float, ...]

    def predict_gain(self, h: History) -> tuple[float, ...]:
        if not h.eligible or self.selector is None:
            return ZERO
        return tuple(map(float, self.selector(h.features(P))))


def fit(records: Sequence[Example]) -> Fit:
    valid = []
    for r in records:
        if (
            r.month not in clock.FIT
            or r.run < 1
            or (r.x is not None and (not r.history.eligible or not math.isfinite(r.x)))
            or (r.y is not None and (r.history.forced or not math.isfinite(r.y)))
        ):
            raise ValueError("invalid fitting example")
        if r.y is not None:
            valid.append(r)
    eligible = [r for r in valid if r.history.eligible]
    # Eligibility precedes inspection of the new plate. Failed measurements
    # participate in the selector with zero benefit and no new covariates.
    by_run = {
        run: _measure([r for r in valid if r.run != run])
        for run in sorted({r.run for r in eligible})
    }
    folds = tuple(_held(by_run[r.run], r) for r in eligible)
    selector = None
    mean = ZERO
    if folds:
        selector = ridge(
            [r.history.features(P) for r in eligible], [f.gain for f in folds]
        )
        mean = tuple(
            math.fsum(f.gain[j] for f in folds) / len(folds) for j in range(len(FEES))
        )
    return Fit(_measure(valid), folds, selector, mean)
