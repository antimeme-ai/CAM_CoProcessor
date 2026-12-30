"""Distinct paid assignments, weak prior and conditional frequency estimates."""

from dataclasses import dataclass
from itertools import product
from math import comb, factorial, prod

import numpy as np

from . import logs
from .layout import COUNTS, INDEX, NEXT, PAIRS, H
from .probability import one as conditional_one


@dataclass(frozen=True)
class Bank:
    one: np.ndarray  # (batch, 84 histories, 6 receipts)
    pair: np.ndarray  # (batch, 28 histories, 21 unordered pairs)


# Digit 0 is an unpurchased point. A low on a high piece has digit 1 or 4.
_HIST = np.array(
    [
        INDEX[tuple(sorted(v - 1 for v in group if v))]
        for group in product(range(7), repeat=4)
    ],
    np.int32,
)


def grouped(data, rule, fee=13):
    """Sufficient grouped counts for the likelihood of an observed path."""
    data = np.asarray(data)
    if data.ndim != 4:
        raise ValueError("use a batch of logs")
    logs.validate(data, rule, fee)
    w, n = data[..., 0], data[..., 1]
    digits = np.where(n > 0, n + 3 * (w == 3), 0)
    h = _HIST[digits @ np.array([343, 49, 7, 1], np.int16)]
    index = h + 210 * np.arange(len(h))[:, None]
    return np.bincount(index.ravel(), minlength=len(h) * 210).reshape(-1, 210)


def _assignments(width):
    """Choose unordered subsets by histograms of multiplicities.

    First choose d earlier pieces and then a disjoint target. Repeated
    receipts can occupy multiple positions without becoming new campaigns.
    """
    hist = 84 if width == 1 else 28
    targets = COUNTS[1:7] if width == 1 else COUNTS[7:28]
    # Number of ways to select j among i pieces of one kind.
    choose = np.array([[comb(i, j) for j in range(5)] for i in range(5)])
    mass = np.zeros((210, hist, len(targets)), np.float64)
    for i, counts in enumerate(COUNTS):
        valid = np.all(COUNTS[:hist] <= counts, axis=1)
        h = COUNTS[:hist][valid]
        pre = choose[counts, h].prod(-1)
        left = (counts - h)[:, None, :]
        mass[i, valid] = pre[:, None] * choose[left, targets].prod(-1)
    return mass.reshape(210, -1)


_ONE = _assignments(1)
_PAIR = _assignments(2)


def full(data):
    """Keep every valid assignment. A selective log cannot supply this bank."""
    groups = grouped(data, logs.Rule.FULL)
    return Bank(
        (groups @ _ONE).reshape(-1, 84, 6), (groups @ _PAIR).reshape(-1, 28, 21)
    )


def _prior():
    # Integrate independent Dirichlet(.5,.25,.25) rows once per campaign.
    m = np.ones(210)
    for i, h in enumerate(H[1:], 1):
        parent = INDEX[h[:-1]]
        event = h[-1]
        hits = COUNTS[parent].reshape(2, 3)[event // 3]
        alpha = (0.5, 0.25, 0.25)[event % 3]
        m[i] = m[parent] * (hits[event % 3] + alpha) / (hits.sum() + 1)
    return m


PRIOR = _prior()
_BASE = conditional_one(PRIOR[None])[0, 0]


def history_weight(i):
    """Multiplicity of h times probability of its particular west assignment."""
    d = len(H[i])
    return factorial(d) / prod(factorial(int(v)) for v in COUNTS[i]) * 0.5**d


def _exposure(i, width):
    d = len(H[i])
    return comb(4, width) * comb(4 - width, d) * 0.8 ** (d + width) * history_weight(i)


def expected(m):
    """Average assignments per campaign for positive integrated moments m."""
    m = np.asarray(m, np.float64)
    if m.ndim != 2 or m.shape[1] != 210 or not np.isfinite(m).all() or np.any(m <= 0):
        raise ValueError("invalid masses")
    h1 = np.array([_exposure(i, 1) for i in range(84)])
    h2 = np.array([_exposure(i, 2) for i in range(28)])
    a, b = PAIRS.T
    pair = NEXT[NEXT[:28, a], b]
    first = m[:, NEXT] * (h1[:, None] * 0.5)
    second = m[:, pair] * (h2[:, None] * np.where(a == b, 0.25, 0.5))
    return Bank(first, second)


_REFERENCE = expected(PRIOR[None])


def smooth(raw, strength):
    if not np.isfinite(strength) or strength <= 0:
        raise ValueError("need a positive smoothing strength")
    return Bank(
        raw.one + strength * _REFERENCE.one, raw.pair + strength * _REFERENCE.pair
    )


def single(counts):
    counts = np.asarray(counts, np.float64)
    if (
        counts.shape[1:] != (84, 6)
        or np.any(counts < 0)
        or not np.isfinite(counts).all()
    ):
        raise ValueError("invalid single counts")
    rows = counts.reshape(len(counts), 84, 2, 3)
    total = rows.sum(-1, keepdims=True)
    if np.any(total <= 0):
        raise ValueError("missing single-answer exposure")
    return rows / total


def backoff(counts, paired):
    """Pool a sparse row with forecasts made after deleting one paid reply."""
    counts = np.asarray(counts, np.float64)
    shape = (28, 21) if paired else (84, 6)
    if counts.shape[1:] != shape or np.any(counts < 0) or not np.isfinite(counts).all():
        raise ValueError("invalid exposures")
    if paired:
        u = _BASE.flatten() / 2
        a, b = PAIRS.T
        initial = u[a] * u[b] * np.where(a == b, 1, 2)
    else:
        initial = _BASE
        counts = counts.reshape(len(counts), 84, 2, 3)
    q = np.empty_like(counts)
    for i, h in enumerate(H[: shape[0]]):
        if not h:
            prior = initial
        else:
            parents = [INDEX[h[:j] + h[j + 1 :]] for j in range(len(h))]
            prior = q[:, parents].mean(1)
        values = counts[:, i]
        q[:, i] = (values + 4 * prior) / (values.sum(-1, keepdims=True) + 4)
    return q
