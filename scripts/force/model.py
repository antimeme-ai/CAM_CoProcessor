"""One observation, two fitted source curves, and four archived alternatives."""

from dataclasses import dataclass
from enum import IntEnum
from typing import NamedTuple

import numpy as np

SETUPS = ((1, 1), (1, 2), (2, 1))
CAL = (1, 3, 5, 6, 7, 9)
QUERY = (2, 4, 8, 10)
GOALS = (150., 200., 250.)


class Condition(NamedTuple):
    rpm: int
    # Nominal feed per tooth in thousandths of an inch, matching the NIST table.
    feed: int


def condition(p: int) -> Condition:
    if p not in range(1, 13):
        raise ValueError(f"Outside the common end-mill grid: {p}")
    return Condition(2500 if p <= 6 else 5000, (p - 1) % 6 + 1)


OPTIONS = tuple(map(condition, QUERY))
Curve = dict[Condition, float]


class Method(IntEnum):
    FROZEN = 1
    PERSIST = 2
    ADD = 3
    ADD_LOCAL = 4
    GAIN = 5
    GAIN_LOCAL = 6
    NEAREST = 7
    NEAREST_LOCAL = 8


def fit(loads: dict[int, float]) -> Curve:
    """Independent affine OLS with intercept at each speed. Only read CAL."""
    curve = {}
    for rpm in (2500, 5000):
        passes = [p for p in CAL if condition(p).rpm == rpm]
        x = np.array([condition(p).feed for p in passes], dtype=float)
        y = np.array([loads[p] for p in passes], dtype=float)
        if not np.isfinite(y).all():
            raise ValueError("Nonfinite calibration force")
        dx = x - x.mean()
        slope = (dx @ (y - y.mean())) / (dx @ dx)
        for c in map(condition, CAL + QUERY):
            if c.rpm == rpm:
                curve[c] = float(y.mean() + slope * (c.feed - x.mean()))
    return curve


def strategies(sources: tuple[Curve, Curve]) -> tuple[int, int]:
    """Select the smallest and largest disagreement before releasing a reading."""
    a, b = sources
    gap = {p: abs(a[condition(p)] - b[condition(p)]) for p in CAL}
    # CAL is in numeric order. Equal gaps keep the first pass.
    return min(CAL, key=gap.get), max(CAL, key=gap.get)


def forecast(sources: tuple[Curve, Curve], method: Method,
             observation: tuple[Condition, float] | None) -> np.ndarray:
    """The observer receives anonymous source fits and at most one reading."""
    a, b = sources
    prior = np.array([(a[c] + b[c]) / 2 for c in OPTIONS])
    if observation is None or method == Method.FROZEN:
        return prior
    c, y = observation
    if not np.isfinite(y):
        raise ValueError("Nonfinite observation")
    if method == Method.PERSIST:
        return np.full_like(prior, y)
    expected = (a[c] + b[c]) / 2
    if method in (Method.ADD, Method.ADD_LOCAL):
        updated = prior + (y - expected)
    elif method in (Method.GAIN, Method.GAIN_LOCAL):
        if expected <= 0:
            raise ValueError("Gain requires a positive prediction at calibration")
        updated = prior * (y / expected)
    elif method in (Method.NEAREST, Method.NEAREST_LOCAL):
        chosen = min(sources, key=lambda source: abs(source[c] - y))
        updated = np.array([chosen[q] for q in OPTIONS])
    else:
        raise ValueError("Unknown observation rule")
    if method in (Method.ADD_LOCAL, Method.GAIN_LOCAL, Method.NEAREST_LOCAL):
        return np.where([q.rpm == c.rpm for q in OPTIONS], updated, prior)
    return updated


@dataclass(frozen=True)
class Trial:
    prediction: np.ndarray
    error: np.ndarray
    probability: np.ndarray
    regret: np.ndarray


def evaluate(prediction: np.ndarray, actual: np.ndarray) -> Trial:
    """Average regret over exact ties. The target response affects scoring only."""
    if prediction.shape != (4,) or actual.shape != (4,) or not np.isfinite((prediction, actual)).all():
        raise ValueError("Expected four finite predictions and four measured responses")
    goals = np.array(GOALS)[:, None]
    distance = np.abs(prediction - goals)
    chosen = distance == distance.min(axis=1, keepdims=True)
    probability = chosen / chosen.sum(axis=1, keepdims=True)
    cost = np.abs(actual - goals)
    excess = cost - cost.min(axis=1, keepdims=True)
    return Trial(prediction, prediction - actual, probability, (probability * excess).sum(axis=1))


@dataclass(frozen=True)
class Fold:
    agree: int
    disagree: int
    trials: dict[tuple[int, Method], Trial]
    diagnostic: Trial


def replay(loads: dict[tuple[int, int], dict[int, float]], target: tuple[int, int]) -> Fold:
    if set(loads) != set(SETUPS) or target not in SETUPS:
        raise ValueError("Expected the three matched setups")
    # Break source ties by ascending numeric (experiment, setup), independent of input order.
    sources = tuple(fit(loads[key]) for key in SETUPS if key != target)
    agree, disagree = strategies(sources)
    predictions = {(0, Method.FROZEN): forecast(sources, Method.FROZEN, None)}
    for p in CAL:
        reading = (condition(p), loads[target][p])
        for method in Method:
            if method != Method.FROZEN:
                predictions[p, method] = forecast(sources, method, reading)

    actual = np.array([loads[target][p] for p in QUERY])
    results = {key: evaluate(pred, actual) for key, pred in predictions.items()}
    # A separate within-setup diagnostic consumes six observations.
    privileged = fit(loads[target])
    diagnostic = evaluate(np.array([privileged[c] for c in OPTIONS]), actual)
    return Fold(agree, disagree, results, diagnostic)
