"""All acquired logs and starts on one physical task, priced in both worlds."""

from dataclasses import dataclass
from enum import IntEnum
from functools import lru_cache

import numpy as np

from . import (
    account,
    banks,
    common,
    controls,
    exact,
    logs,
    plans,
    probability,
    registry,
    sealed,
)
from .issue import View
from .registry import Arm, Model

DEN = (8 * 500**4, 4000**4)


class Metric(IntEnum):
    NET = 0
    STROKES = 1
    POINTS = 2
    DECLARATIONS = 3
    PASSES = 4
    REMOVED = 5
    LOSS1 = 6
    LOSS2 = 7
    LOSS3 = 8
    LOSS4 = 9
    LATCH = 10
    REACH1 = 11
    REACH2 = 12
    REACH3 = 13
    REACH4 = 14
    BUY1 = 15
    BUY2 = 16
    BUY3 = 17
    BUY4 = 18
    NEGATIVE1 = 19
    NEGATIVE2 = 20
    NEGATIVE3 = 21
    NEGATIVE4 = 22
    LAST = 23
    INVEST = 24
    SAVE = 25
    # Common histories. These include work a deployment may never reach.
    FIRST = 26
    REPLY = 27
    WRONG_FIRST = 28
    WRONG_REPLY = 29
    STOP = 30
    FORCED_INVEST = 31
    FORCED_SAVE = 32
    # Conditional forecasts and likelihood-weighted estimates are distinct.
    IMMEDIATE_ERROR = 33
    BRANCH_ERROR = 34
    OFFER_ERROR = 35
    MARGINAL_ERROR = 36
    PAIR_ERROR = 37
    DRIFT = 38
    PRODUCT_IMMEDIATE = 39
    PRODUCT_BRANCH = 40
    PRODUCT_OFFER = 41
    CELL_ERROR = 42


@lru_cache(maxsize=3)
def paired(n):
    """Match an intervention or an alternate planner by attachment and start."""
    result = np.full(len(sealed.axis(n)), -1, int)
    for x in registry.methods(n):
        m, view = x.model, x.view
        shared = m.method(View.SHARED)
        if view in (View.ERASE, View.SIMULTANEOUS, View.LOCAL):
            ref = m.method() if m.arm == Arm.UPDATE else shared
        elif m.source > 1:
            ref = Model(m.arm).method(view)
        elif view == View.COMPLETE and shared in registry.methods(n):
            ref = shared
        else:
            continue
        result[list(sealed.where(n, x))] = sealed.where(n, ref)
    result.flags.writeable = False
    return result


@lru_cache(maxsize=2)
def _constant(fee):
    q = probability.one(banks.PRIOR[None])
    return np.stack(
        [
            controls.schedule(0, fee),
            controls.schedule(2, fee),
            controls.schedule(1, fee),
            plans.solve(q, fee).code[0],
        ]
    )


@dataclass(frozen=True)
class Played:
    unique: int
    code: np.ndarray
    half: np.ndarray
    value: np.ndarray
    change: np.ndarray


def _reference(code, law, fee):
    code[:, :4] = _constant(fee)
    values = np.empty(5)
    for k in controls.Know:
        model = controls.informed(law, fee, k)
        code[:, 4 + int(k)] = model.code[0]
        if k in (controls.Know.GREEDY, controls.Know.ONE):
            # The short-lookahead prices are not expected deployment returns.
            values[k] = np.nan
        else:
            values[k] = exact.net(model.value[0], fee)
    return values


def _checks(law, fee, q, half, values, draw, cash):
    if not np.array_equal(half / (2 * DEN[draw]), q[:, :, Metric.NET]):
        raise ArithmeticError("physical amount lost precision")
    if draw:
        g = (12 - fee / 2) - 12 * law[:, :, 0].mean(0) / 100
        expected = 92.8 - 2 * fee + 1.6 * np.maximum(g, 0).sum()
        if abs(values[4] - expected) > 1.0e-11:
            raise ArithmeticError("independent optimum disagrees with fixed subset")
    for k in (4,) if draw else (0, 3):
        if not np.allclose(q[:, 4 + k, Metric.NET], values[k], atol=1.0e-11, rtol=0.0):
            raise ArithmeticError("informed plan disagrees with physical return")
    if np.any(half[:, (4, 8)[draw]] != cash):
        raise ArithmeticError("wrong optimal policy")


def play(codes, law, fee, n):
    """Never modify the learned actions. Reference columns must be empty."""
    fee = logs.price(fee)
    cols = len(sealed.axis(n))
    if (
        codes.ndim != 3
        or codes.shape[1:] != (cols, 285)
        or not len(codes)
        or np.any(codes[:, :9])
    ):
        raise ValueError("use registered policy slots with empty references")
    b = len(codes)
    code = codes.copy()
    values = _reference(code, law, fee)
    flat = code.reshape(-1, 285)
    bill = account.evaluate(flat, law, fee)
    half = np.empty((b, 2, cols), np.int64)
    value = np.full((b, 2, cols, len(Metric)), np.nan)
    change = np.full((b, 2, cols, len(common.Changes._fields)), np.nan)
    other = paired(n)
    use = other >= 0
    for d, (s, x) in enumerate(zip(bill.scores, bill.flows, strict=True)):
        if x.den != DEN[d]:
            raise ArithmeticError("wrong population denominator")
        half[:, d] = x.half.reshape(b, cols)
        forced = common.forced(law, fee, bool(d))
        result = np.column_stack(
            [
                s.net,
                s.strokes,
                s.points,
                s.declarations,
                s.passes,
                s.removed,
                x.loss / (2 * x.den),
                x.reach / x.den,
                x.asked / x.den,
                x.negative / x.den,
                x.last / x.den,
                x.investment / x.den,
                x.savings / (2 * x.den),
                *forced.loss(flat),
            ]
        )
        value[:, d, :, : Metric.IMMEDIATE_ERROR] = result.reshape(b, cols, -1)
        _checks(law, fee, value[:, d], half[:, d], values, d, x.ceiling)
        diff = forced.changed(
            code[:, use].reshape(-1, 285), code[:, other[use]].reshape(-1, 285)
        )
        change[:, d][:, use] = np.column_stack(diff).reshape(b, int(use.sum()), -1)
    return Played(bill.unique, code, half, value, change)
