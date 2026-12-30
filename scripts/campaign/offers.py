"""Expose both offered orders without releasing either actual answer."""

from dataclasses import dataclass
from itertools import product
from operator import index

import numpy as np

from . import decoder, issue, plans, probability, records
from .issue import View
from .layout import ACTIVE, LEFT, STATES

_BITS = np.array([4, 8, 16], np.uint8)
_AVAILABLE = STATES[:, 1:] > 0
_PAIR = LEFT == 2
_H = STATES[_PAIR, 0, None]
_TYPE = np.arange(2)
_OTHER = np.minimum(np.maximum(STATES[_PAIR, 2, None] - _TYPE, 0), 1)


@dataclass(frozen=True)
class Surface:
    fee: int
    signed: bool
    code: np.ndarray
    proposed: np.ndarray
    available: np.ndarray
    first: np.ndarray
    total: np.ndarray
    branch: np.ndarray
    receipt: np.ndarray
    high: np.ndarray

    def amount(self, row, code):
        """One possibly edited intervention, in currency above settlement."""
        i, k = index(row), index(code)
        if i not in range(285) or not ACTIVE[i]:
            raise ValueError("not a fresh decision")
        if k == 0:
            return 0.0
        a = (k & 3) - 2
        if k < 0 or a < 0 or not self.available[i, a] or k > (31 if _PAIR[i] else 3):
            raise ValueError("invalid order or continuation")
        if not _PAIR[i]:
            return float(self.total[i, a])
        yes = k & _BITS != 0
        return float(self.first[i, a] + self.branch[i, a, yes].sum())

    def match(self, other):
        """A losing order can have a different continuation at the same winning byte."""
        if (self.fee, self.signed) != (other.fee, other.signed):
            raise ValueError("incompatible forecast")
        for a, b in (
            (self.code, other.code),
            (self.proposed, other.proposed),
            (self.available, other.available),
        ):
            records.same(a, b)
        for k in ("first", "total", "receipt", "branch", "high"):
            x, y = getattr(self, k), getattr(other, k)
            if x.shape != y.shape or not np.allclose(
                x, y, atol=1.0e-8, rtol=0.0, equal_nan=True
            ):
                raise ValueError("reloaded offer changed")


def price(model, common, fee, view):
    if model.valid.shape != (1,) or not model.valid[0]:
        raise ValueError("expected one successful estimator")
    view = View(view)
    earlier = model.own if view == View.COMPLETE else common
    q = model.terms(common, fee, view)
    plan = plans.solve(earlier, fee, q)
    code = plan.code[0]
    proposed = np.broadcast_to(np.array([2, 3], np.uint8), (285, 2)).copy()
    total = plan.offers[0].copy()
    receipt = earlier[0, STATES[:, 0]].copy()
    first = receipt @ plans.gains(fee)
    branch = np.full_like(receipt, np.nan)
    high = np.full_like(receipt, np.nan)
    h = (0, _H, _TYPE, _OTHER)
    first[_PAIR] = q.first[h]
    branch[_PAIR] = q.branch[h]
    signed = model.signed is not None
    if signed:
        info = decoder.reprice(model.signed, common, fee)
        receipt[_PAIR] = info.receipt[0, _H, _TYPE]
    else:
        pair = model.pairs(view)[h]
        mass = pair.sum(-1)
        receipt[_PAIR] = mass
        high[_PAIR] = np.divide(
            pair[..., 1:].sum(-1), mass, out=np.full_like(mass, np.nan), where=mass > 0
        )
    proposed[_PAIR] += ((branch[_PAIR] > 1.0e-11) * _BITS).sum(-1, dtype=np.uint8)
    for x in (first, total, receipt, branch, high):
        x[~_AVAILABLE] = np.nan
    proposed[~_AVAILABLE] = 0
    used = code != 0
    if np.any(proposed[used, (code[used] & 3) - 2] != code[used]):
        raise ArithmeticError("default commitment disagrees with issued decision")
    return Surface(
        fee,
        signed,
        code,
        proposed,
        _AVAILABLE.copy(),
        first,
        total,
        branch,
        receipt,
        high,
    )


def classroom():
    """Constructed balanced example of review 100, never used for training."""
    first = product([(8, 90, 2), (92, 6, 2)], [(8, 45, 47), (8, 47, 45)])
    second = product([(8, 2, 90), (92, 2, 6)], [(92, 3, 5), (92, 5, 3)])
    return np.array([*first, *second], np.uint8)


def known(law, fee):
    """For the teaching example require the exact informed policy too."""
    from . import exact

    mass = exact.masses(law)[None]
    one = probability.one(mass)
    predict = issue.Estimate(np.array([True]), one, probability.pair(mass))
    s = price(predict, one, fee, View.COMPLETE)
    records.same(s.code, exact.oracle(law, fee).code[0])
    return s
