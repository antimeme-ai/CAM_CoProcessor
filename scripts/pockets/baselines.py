"""Conventional comparators for finding large absolute deviations in a fixed pool.

Distances are physical millimetres. Labels and predictions are signed micrometres.
Only uniform_miss, an evaluator calculation, receives the whole test label array.
"""

import math
from dataclasses import dataclass

import numpy as np


def _array(values, ndim):
    a = np.asarray(values, dtype=np.float64)
    if a.ndim != ndim or not np.isfinite(a).all():
        raise ValueError(f"Expected a finite {ndim}-dimensional array")
    return a


def _geometry(n, distances, paid):
    d = _array(distances, 2)
    if (not n or d.shape != (n, n) or np.any(d < 0) or np.any(d.diagonal() != 0)
            or not np.allclose(d, d.T, rtol=1e-12, atol=0)):
        raise ValueError("Expected a symmetric distance matrix with a zero diagonal")
    ids = np.asarray(paid)
    if (ids.ndim != 1 or (ids.size and ids.dtype.kind not in "iu")
            or np.any(ids < 0) or np.any(ids >= n) or np.unique(ids).size != ids.size):
        raise ValueError("Paid indices must be distinct integers in the catalogue")
    return d, ids.astype(np.intp, copy=False)


def coverage(xyz, distances, paid) -> np.ndarray:
    """Start nearest the centroid, then maximize distance to the nearest paid site."""
    xyz = _array(xyz, 2)
    d, ids = _geometry(len(xyz), distances, paid)
    if not ids.size:
        # Keep the centroid in a local frame. Opposite endpoints then cancel
        # exactly even when their midpoint is inexact in global coordinates.
        local = xyz - xyz.min(axis=0)
        local -= local.max(axis=0) / 2
        centroid = np.array([math.fsum(axis) / len(xyz) for axis in local.T])
        return -np.square(local - centroid).sum(axis=1)
    return d[:, ids].min(axis=1)


def _row_dot(rows, vector):
    # A batched BLAS product can accumulate its final rows differently.
    # Reduce a contiguous feature axis so identical candidates tie exactly.
    if np.shape(vector) != (rows.shape[1],):
        raise ValueError("Incompatible descriptor and coefficient widths")
    return (np.ascontiguousarray(rows) * vector).sum(axis=1)


@dataclass(frozen=True)
class ResidualModel:
    intercept: float
    slopes: np.ndarray
    variance: float
    distance_scale: float

    def mean(self, x) -> np.ndarray:
        return _row_dot(_array(x, 2), self.slopes) + self.intercept

    def posterior(self, x, distances, paid, values) -> tuple[np.ndarray, np.ndarray]:
        """Condition afresh on the paid prefix and return latent mean and SD."""
        prior = self.mean(x)
        d, ids = _geometry(len(prior), distances, paid)
        y = _array(values, 1)
        if len(y) != len(ids):
            raise ValueError("Every paid site needs exactly one signed reading")
        if not ids.size or self.variance == 0:
            return prior, np.full_like(prior, math.sqrt(self.variance))

        # Divide the kernel and noise by signal variance. K_pp / variance
        # has unit diagonal before adding 0.01 observation noise.
        cross = np.exp(-0.5 * np.square(d[:, ids] / self.distance_scale))
        factor = np.linalg.cholesky(cross[ids] + 0.01 * np.eye(len(ids)))
        projected = np.ascontiguousarray(np.linalg.solve(factor, cross.T).T)
        residual = np.linalg.solve(factor, y - prior[ids])
        mean = prior + _row_dot(projected, residual)
        fraction = 1 - np.square(projected).sum(axis=1)
        # Allow roundoff in the squared norm. There is no noise term at query time.
        if (not np.isfinite(mean).all() or not np.isfinite(fraction).all()
                or fraction.min() < -64 * len(ids) * np.finfo(float).eps):
            raise ValueError("Invalid GP posterior or materially negative variance")
        return mean, np.sqrt(self.variance * np.maximum(fraction, 0))


def fit(x, y, weights, distance_scale) -> ResidualModel:
    """Weighted ridge with an unpenalized intercept and a residual GP prior."""
    x = _array(x, 2)
    y = _array(y, 1)
    w = _array(weights, 1)
    if not x.size or len(x) != len(y) or len(w) != len(y):
        raise ValueError("Training descriptors, labels and weights must share rows")
    if np.any(w < 0) or not math.isclose(w.sum(), 1, rel_tol=1e-12):
        raise ValueError("Expected nonnegative training weights summing to one")
    if not math.isfinite(distance_scale) or distance_scale <= 0:
        raise ValueError("The training distance scale must be finite and positive")

    # Centering the target around one observation preserves a constant exactly.
    center = np.average(x, axis=0, weights=w)
    offset = y[0] + np.average(y - y[0], weights=w)
    z = x - center
    gram = z.T @ (w[:, None] * z) + 0.001 * np.eye(x.shape[1])
    slopes = np.linalg.solve(gram, z.T @ (w * (y - offset)))
    intercept = offset - center @ slopes
    variance = w @ np.square(y - (_row_dot(x, slopes) + intercept))
    if not math.isfinite(variance):
        raise ValueError("Nonfinite training residual variance")
    return ResidualModel(float(intercept), slopes, float(variance), float(distance_scale))


def _positive_part(delta: float, sigma: float) -> float:
    """Expected positive part of a normal variable with the indicated mean and SD."""
    if sigma == 0:
        return max(delta, 0.)
    z = delta / sigma
    if not math.isfinite(z):
        return max(delta, 0.)
    probability = 0.5 * math.erfc(-z / math.sqrt(2))
    density = math.exp(-0.5 * z * z) / math.sqrt(2 * math.pi)
    return max(0., delta * probability + sigma * density)


def improvement(mean, sigma, incumbent) -> np.ndarray:
    """E[(|X| - b)+] is the sum of positive gains in the two normal tails."""
    mean = _array(mean, 1)
    sigma = _array(sigma, 1)
    if sigma.shape != mean.shape or np.any(sigma < 0):
        raise ValueError("Expected one nonnegative standard deviation per mean")
    if not math.isfinite(incumbent) or incumbent < 0:
        raise ValueError("Expected a finite nonnegative incumbent")
    b = float(incumbent)
    return np.fromiter(
        (_positive_part(float(mu) - b, float(sd)) + _positive_part(-float(mu) - b, float(sd))
         for mu, sd in zip(mean, sigma)), dtype=float, count=len(mean))


def _integer(value):
    return isinstance(value, (int, np.integer)) and not isinstance(value, bool)


def uniform_miss(y, budget: int, forced: int | None = None) -> np.ndarray:
    """Exact mean gap for each budget, optionally conditioned on one first purchase."""
    magnitudes = np.abs(_array(y, 1))
    n = len(magnitudes)
    if not n or not _integer(budget) or not 0 <= budget <= n:
        raise ValueError("Budget must be an integer within the catalogue size")
    misses = np.empty(int(budget))
    largest = magnitudes.max()
    incumbent = 0.
    start = 0
    if forced is not None:
        if not _integer(forced) or not 0 <= forced < n:
            raise ValueError("Invalid forced site")
        incumbent = magnitudes[forced]
        magnitudes = np.delete(magnitudes, forced)
        misses[:1] = largest - incumbent
        start = 1
    # In a sorted pool the largest sampled index i has C(i, k-1) subsets
    # of size k ending there. Distinct indices count even when magnitudes tie.
    gaps = largest - np.maximum(incumbent, np.sort(magnitudes))
    for j in range(start, len(misses)):
        k = j - start + 1
        total = math.comb(len(gaps), k)
        misses[j] = math.fsum(gaps[i] * (math.comb(i, k - 1) / total)
                              for i in range(k - 1, len(gaps)))
    return misses
