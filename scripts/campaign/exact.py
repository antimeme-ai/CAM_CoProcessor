"""Evaluation-only laws. Informed optima in integer half units."""

from math import comb

import numpy as np

from .layout import INDEX, NEXT, ROW, STATES, H
from .logs import price
from .plans import Look, Plan, weighted
from .population import _check


def masses(law):
    """8 x 100^4 times the probability of one specified sequence given types."""
    return _products(_check(law).reshape(8, 6).astype(np.int64), 100)


def _products(table, denominator):
    by_slot = np.empty((210, len(table)), np.int64)
    by_slot[0] = denominator**4
    for i, h in enumerate(H[1:], 1):
        by_slot[i] = (by_slot[INDEX[h[:-1]]] // denominator) * table[:, h[-1]]
    return by_slot.sum(axis=1)


def oracle(law, fee, mode=Look.FULL):
    return _solve(masses(law), fee, mode)


def _solve(m, fee, mode):
    gain = (24 - price(fee)) * m[:84, None] - 24 * m[NEXT[:, [0, 3]]]
    decision = weighted(gain[None], mode=mode)
    scale = 2 * m[STATES[:, 0]]
    return Plan(decision.code, decision.offers / scale[:, None], decision.value / scale)


def net(value, fee, west=(0.2, 0.4, 0.4), n=4):
    """Integrate root values above direct treatment for an optimal tree."""
    x, y, z = west
    base = n * (44 * (y + z) - 12 - price(fee) / 2)
    for k in range(1, n + 1):
        for a in range(k + 1):
            b = k - a
            mass = comb(n, k) * comb(k, a) * x ** (n - k) * y**a * z**b
            base += mass * value[ROW[0, a, b]]
    return base
