"""Exact finite predictive alignment on the 28 × 21 paired bank."""

from dataclasses import dataclass

import numpy as np


@dataclass(frozen=True)
class Spectrum:
    rows: np.ndarray
    cols: np.ndarray
    s: np.ndarray


def _normalized(raw, normalized=False):
    a = np.ascontiguousarray(raw, dtype=np.float64)
    if (
        a.shape[1:] != (28, 21)
        or not a.size
        or not np.isfinite(a).all()
        or np.any(a < 0)
    ):
        raise ValueError("use finite nonnegative pair banks")
    total = a.sum((1, 2), keepdims=True)
    if not np.isfinite(total).all():
        raise ValueError("exposure overflow")
    if normalized:
        if np.max(np.abs(total - 1)) > 1.0e-13:
            raise ValueError("the supplied bank is not normalized")
        # A redundant reduction can change the sign convention in an
        # almost symmetric basis used to initialize a fixed target.
        p = a
    else:
        p = a / np.where(total > 0, total, 1)
    r, c = p.sum(2), p.sum(1)
    sr, sc = np.sqrt(r), np.sqrt(c)
    centered = (
        (p - r[:, :, None] * c[:, None])
        / np.where(sr > 0, sr, 1)[:, :, None]
        / np.where(sc > 0, sc, 1)[:, None]
    )
    # The first column of this reflector is minus the mass direction.
    # After removing it the remaining twenty columns span its complement.
    u = sc.copy()
    u[:, 0] += 1
    u /= np.linalg.norm(u, axis=1, keepdims=True)
    q = np.eye(21)[:, 1:] - 2 * u[:, :, None] * u[:, None, 1:]
    return p, r, c, centered @ q, q


def observed(raw):
    """Report even a sparse bank. Zero masses contribute no directions.

    Pad singular spectra with zeros. An entirely empty bank is missing,
    distinguishable from a measured independent distribution.
    """
    _, r, c, m, _ = _normalized(raw)
    s = np.linalg.svd(m, compute_uv=False)
    rows, cols = (r > 0).sum(1), (c > 0).sum(1)
    s[rows == 0] = np.nan
    return Spectrum(rows, cols, s)


def _basis(block):
    """Choose unit vectors from projected coordinate axes of a tied space."""
    projector = block @ block.T
    chosen = np.empty_like(block)
    for j in range(block.shape[1]):
        lengths = np.diag(projector)
        pos = np.flatnonzero(lengths.max() - lengths <= 1.0e-13)[0]
        v = projector[:, pos].copy()
        for _ in range(2):
            v -= chosen[:, :j] @ (chosen[:, :j].T @ v)
        v /= np.linalg.norm(v)
        chosen[:, j] = v
        projector -= np.outer(v, v)
    return chosen


def _canonical(v, s):
    # For singletons the projected-axis rule just fixes the sign.
    w = np.abs(v)
    pivot = np.argmax(w.max(1, keepdims=True) - w <= 1.0e-13, axis=1)
    v *= np.sign(np.take_along_axis(v, pivot[:, None], axis=1))
    for k in np.flatnonzero(np.any(np.abs(np.diff(s, axis=1)) <= 1.0e-13, axis=1)):
        i = 0
        while i < 20:
            j = i + 1
            while j < 20 and s[k, i] - s[k, j] <= 1.0e-13:
                j += 1
            if j > i + 1:
                v[k, :, i:j] = _basis(v[k, :, i:j])
            i = j
    return v


def _width(d):
    if not isinstance(d, (int, np.integer)) or isinstance(d, bool) or d < 0 or d > 20:
        raise ValueError("expected an integer width from 0 to 20")
    return int(d)


@dataclass(frozen=True)
class Aligned:
    p: np.ndarray
    r: np.ndarray
    c: np.ndarray
    s: np.ndarray
    z: np.ndarray
    f: np.ndarray

    def cells(self, width):
        """Raw conditional pair table before any probability repair."""
        d = _width(width)
        if d == 0:
            return np.broadcast_to(self.c[:, None], self.p.shape).copy()
        # Subtract discarded contributions from the empirical conditional.
        # This equivalent expression preserves even rare cells at full width.
        tail = self.f[:, :, d:] @ self.z[:, :, d:].swapaxes(1, 2)
        return self.p / self.r[:, :, None] - self.c[:, None] * tail

    def optimum(self, width):
        d = _width(width)
        return d - (self.s[:, :d] ** 2).sum(1)


def fit(raw, *, normalized=False):
    """Centered, whitened targets and unrestricted context predictions."""
    p, r, c, m, q = _normalized(raw, normalized)
    if np.any(r <= 0) or np.any(c <= 0):
        raise ValueError("need positive marginal exposures for a full code")
    _, s, right = np.linalg.svd(m, full_matrices=False)
    v = _canonical(q @ right.swapaxes(1, 2), s)
    z = v / np.sqrt(c[:, :, None])
    f = (p @ z) / r[:, :, None]
    return Aligned(p, r, c, s, z, f)
