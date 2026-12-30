"""Audit native net against a separate integer flow over the issued decisions."""

from dataclasses import dataclass
from math import comb

import numpy as np

from . import bridge, exact, logs, plans, population
from .layout import ACTIVE, LEFT, NEXT, ROW, STATES, validate_policy


def scale(law, redraw):
    if redraw:
        row = population._check(law).sum(0, dtype=np.int64)
        return exact._products(row.reshape(1, 6), 800)
    return exact.masses(law)


def _openings():
    w = np.zeros(285, np.int64)
    for k in range(1, 5):
        for a in range(k + 1):
            w[ROW[0, a, k - a]] = comb(4, k) * comb(k, a) * 2**k
    return w


_OPEN = _openings()
_BITS = np.array([4, 8, 16], np.uint8)
_ORDER = tuple(
    int(i) for k in (4, 3, 2, 1) for i in np.flatnonzero(ACTIVE & (LEFT == k))
)


@dataclass(frozen=True)
class Flow:
    """Counts divide by den. Prices, losses and savings divide by twice den."""

    den: int
    ceiling: int
    half: np.ndarray
    loss: np.ndarray
    reach: np.ndarray
    asked: np.ndarray
    negative: np.ndarray
    last: np.ndarray
    investment: np.ndarray
    savings: np.ndarray


def follow(code, law, fee, redraw):
    """Propagate path multiplicities through the actual commitments.

    M(h) already includes the probability of one specified ordered series
    of replies conditional on its west types. The forward paths therefore
    carry only counts of ways to have reached a particular h.
    """
    validate_policy(code)
    if code.ndim != 2:
        raise ValueError("use a flat batch of policies")
    m = scale(law, redraw)
    fee = logs.price(fee)
    g = (24 - fee) * m[:84, None] - 24 * m[NEXT[:, [0, 3]]]
    best = plans.weighted(g[None])
    v, offers = best.value[0], best.offers[0]
    den = int(m[0]) * 625
    direct = (928 - 20 * fee) * (den // 5)
    ceiling = direct + int(v @ _OPEN)
    b = len(code)
    paths = np.tile(_OPEN, (b, 1))
    half = np.full(b, direct, np.int64)
    loss = np.zeros((b, 5), np.int64)
    reach = np.zeros((b, 4), np.int64)
    asked = np.zeros_like(reach)
    negative = np.zeros_like(reach)
    last = np.zeros(b, np.int64)
    investment = np.zeros(b, np.int64)
    savings = np.zeros(b, np.int64)
    for row in _ORDER:
        h, a, d = STATES[row]
        k = int(a + d)
        count = paths[:, row]
        act = code[:, row] & 3
        reach[:, k - 1] += count * m[h]
        # Loss of stop or the first selected action with optimal future.
        loss[:, k - 1] += count * v[row]
        for j, available in enumerate((a, d)):
            if not available:
                continue
            take = count * (act == j + 2)
            price = g[h, j]
            asked[:, k - 1] += take * m[h]
            half += take * price
            loss[:, k - 1] -= take * offers[row, j]
            if price < 0:
                negative[:, k - 1] += take * m[h]
            if k == 1:
                continue
            left2, left3 = a - int(j == 0), d - int(j == 1)
            replies = NEXT[h, 3 * j : 3 * j + 3]
            if k > 2:
                for child in ROW[replies, left2, left3]:
                    paths[:, child] += take
                continue
            branch = g[replies, int(left3)]
            bought = (code[:, row, None] & _BITS) != 0
            extra = bought @ branch
            last += take * (bought @ m[replies])
            half += take * extra
            loss[:, 4] += take * (np.maximum(0, branch).sum() - extra)
            if price < 0:
                # With a negative first gain the best fixed subset buys
                # only the companion, if profitable, or neither. Count
                # only plans which strictly beat that stronger reference.
                total = price + extra - max(0, g[h, int(left3)])
                investment += take * (total > 0) * m[h]
                savings += take * np.maximum(total, 0)
    if (
        np.any(loss < 0)
        or np.any(half + loss.sum(1) != ceiling)
        or np.any(asked > reach)
        or np.any(last > asked[:, 1])
        or np.any(negative > asked)
        or np.any(investment > negative[:, 1])
        or (redraw and np.any(investment))
    ):
        raise ArithmeticError("inconsistent path or natural decision loss")
    return Flow(
        den, ceiling, half, loss, reach, asked, negative, last, investment, savings
    )


@dataclass(frozen=True)
class Evaluation:
    unique: int
    scores: tuple[bridge.Scores, bridge.Scores]
    flows: tuple[Flow, Flow]


def evaluate(code, law, fee):
    """One native execution per distinct active table, all input addresses restored."""
    validate_policy(code)
    if code.ndim != 2:
        raise ValueError("use a flat batch of policies")
    _, index, reverse = np.unique(
        code[:, ACTIVE], axis=0, return_index=True, return_inverse=True
    )
    back = reverse.reshape(-1)
    actual = code[index]
    rows = bridge.audit(actual, fee)
    half = bridge.bills(rows, fee)
    points = rows[:, :, 1].astype(np.int64) - 4
    scores = []
    flows = []
    for redraw in (False, True):
        w = population.weights(law, redraw)
        native = bridge.score(rows, w, fee, actual)
        x = follow(code, law, fee, redraw)
        if (
            x.den != w.sum()
            or not np.array_equal((half @ w)[back], x.half)
            or not np.array_equal((points @ w)[back], x.asked.sum(1) + x.last)
        ):
            raise ArithmeticError("native execution disagrees with earned histories")
        scores.append(
            bridge.Scores(
                *(
                    a[back]
                    for a in (
                        native.net,
                        native.strokes,
                        native.points,
                        native.declarations,
                        native.passes,
                        native.removed,
                    )
                )
            )
        )
        flows.append(x)
    return Evaluation(len(actual), tuple(scores), tuple(flows))
