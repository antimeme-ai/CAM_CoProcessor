"""Carry actual acquisition cost into the future price of four-piece work."""

from dataclasses import dataclass
from operator import index

import numpy as np

from . import statistics

HORIZONS = (512, 5120, 51200)


def cross(upfront, gain):
    """First nonnegative cumulative amount and first subsequent strict loss.

    Arguments have the same unit. Minus one is the absent horizon.
    """
    a, b = index(upfront), index(gain)
    if a < 0:
        return (-(a // b) if b > 0 else -1), -1
    return 0, (a // (-b) + 1 if b < 0 else -1)


@dataclass(frozen=True)
class Recovery:
    den: int
    upfront: np.ndarray
    gain: np.ndarray
    times: np.ndarray
    erosion: np.ndarray
    first: np.ndarray
    expire: np.ndarray
    now: np.ndarray
    later: np.ndarray
    never: np.ndarray
    eroding: np.ndarray
    percentiles: np.ndarray

    def after(self, horizon):
        h = index(horizon)
        if h < 0:
            raise ValueError("use a nonnegative deployment horizon")
        return self.upfront + h * self.gain

    def summary(self, samples):
        return tuple(
            statistics.paired(self.after(t), self.den, samples) for t in (0, *HORIZONS)
        )


def recover(upfront, gain, den):
    den = index(den)
    a = statistics._integer(upfront)
    b = statistics._integer(gain)
    if a.shape != b.shape or den <= 0:
        raise ValueError("match acquisition and deployment charges")
    times = np.empty(a.shape, object)
    erosion = np.empty_like(times)
    percentiles = np.full((a.shape[1], 3), np.nan)
    pooled = []
    for i, (before, after) in enumerate(zip(a.T, b.T, strict=True)):
        for t, (x, y) in enumerate(zip(before, after, strict=True)):
            times[t, i], erosion[t, i] = cross(x, y)
        pooled.append(cross(sum(before), sum(after)))
        values = times[:, i]
        paid = values[values > 0]
        if len(paid):
            percentiles[i] = np.quantile(paid.astype(float), [0.25, 0.5, 0.75])
    first, expire = np.asarray(pooled, object).T
    return Recovery(
        den,
        a,
        b,
        times,
        erosion,
        first,
        expire,
        (times == 0).sum(0),
        (times > 0).sum(0),
        (times < 0).sum(0),
        (erosion > 0).sum(0),
        percentiles,
    )


def against(panel, productive):
    """Always pay the training bill at 6.5, whatever the deployment law."""
    multiplier, r = divmod(panel.den, panel.initial_den)
    if r or multiplier <= 0 or np.any(panel.initial[:, productive]):
        raise ValueError("invalid productive comparator or incompatible denominators")
    a = statistics._integer(panel.initial) * int(multiplier)
    cash = statistics._integer(panel.cash)
    return recover(a, cash - cash[:, productive, None], panel.den)
