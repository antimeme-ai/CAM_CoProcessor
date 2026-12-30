"""Prediction from an unlabelled mixture, independent of how it was fitted."""

import numpy as np

from .layout import INDEX, NEXT, H


def features(tables):
    """Likelihood of each one ordered receipt sequence given its west types."""
    x = np.asarray(tables, np.float64)
    if (
        x.ndim != 4
        or not x.size
        or x.shape[2:] != (2, 3)
        or np.any(x <= 0)
        or not np.isfinite(x).all()
    ):
        raise ValueError("expected positive paired rows")
    if np.max(np.abs(x.sum(-1) - 1)) > 1.0e-10:
        raise ValueError("invalid row total")
    q = (x / x.sum(-1, keepdims=True)).reshape(*x.shape[:2], 6)
    out = np.ones((*q.shape[:2], 210))
    for j, h in enumerate(H[1:], 1):
        out[..., j] = out[..., INDEX[h[:-1]]] * q[..., h[-1]]
    return out


def masses(tables, weights):
    """Average products within the same component, never across components."""
    terms = features(tables)
    w = np.asarray(weights, np.float64)
    if (
        w.shape != terms.shape[:2]
        or np.any(w < 0)
        or not np.isfinite(w).all()
        or np.max(np.abs(w.sum(1) - 1)) > 1.0e-10
    ):
        raise ValueError("invalid mixture weights")
    return ((w / w.sum(-1, keepdims=True))[:, None, :] @ terms).squeeze(1)


def _positive(m):
    m = np.asarray(m, np.float64)
    if (
        m.ndim != 2
        or m.shape[1] != 210
        or not m.size
        or not np.isfinite(m).all()
        or np.any(m <= 0)
    ):
        raise ValueError("missing or nonpositive history mass")
    return m


def one(m):
    m = _positive(m)
    return (m[:, NEXT] / m[:, :84, None]).reshape(len(m), 84, 2, 3)


def pair(m):
    m = _positive(m)
    table = m[:, NEXT[NEXT[:28]]] / m[:, :28, None, None]
    return table.reshape(len(m), 28, 2, 3, 2, 3).swapaxes(3, 4)
