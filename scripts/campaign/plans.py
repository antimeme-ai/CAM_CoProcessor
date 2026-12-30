"""Price the remaining work, then issue one action or one contingent plan."""

from dataclasses import dataclass
from enum import IntEnum

import numpy as np

from .layout import LEFT, NEXT, ROW, STATES, validate_policy
from .logs import price


class Look(IntEnum):
    FULL = 0
    GREEDY = 1
    ONE = 2


@dataclass(frozen=True)
class Quote:
    """First gains and signed, probability-weighted contributions.

    Axes are fit, paid history, first type, companion type and (only
    for branch) first reply. A branch is the value of buying on this
    particular reply compared to treating the second directly.
    """

    first: np.ndarray
    branch: np.ndarray
    fee: int


@dataclass(frozen=True)
class Plan:
    code: np.ndarray
    offers: np.ndarray
    value: np.ndarray


def _probabilities(x, shape):
    x = np.asarray(x, np.float64)
    if x.shape[1:] != shape or not x.size or not np.isfinite(x).all() or np.any(x < 0):
        raise ValueError("invalid forecast shape or probability")
    axes = (-1, -2) if len(shape) == 5 else -1
    mass = x.sum(axis=axes, keepdims=True)
    if np.max(np.abs(mass - 1)) > 1.0e-10:
        raise ValueError("forecast masses do not sum to one")
    return x / mass


def gains(fee):
    return np.array([0.0, 12.0, 12.0]) - price(fee) / 2


def updates(one):
    """Expand q_i(s | h) q_j(t | h + (i,s)) for each ordered query."""
    one = _probabilities(one, (84, 2, 3))
    first = one[:, :28, :, None, :, None]
    child = one[:, NEXT[:28].reshape(28, 2, 3)]
    return first * child.swapaxes(3, 4)


def simultaneous(one):
    """The two answers have independent pre-query forecasts."""
    one = _probabilities(one, (84, 2, 3))
    return one[:, :28, :, None, :, None] * one[:, :28, None, :, None, :]


def erase(pair):
    """Erase dependence while keeping both marginals of this order."""
    pair = _probabilities(pair, (28, 2, 2, 3, 3))
    return pair.sum(-1, keepdims=True) * pair.sum(-2, keepdims=True)


def quote(pair, fee):
    pair = _probabilities(pair, (28, 2, 2, 3, 3))
    gain = gains(fee)
    return Quote(pair.sum(-1) @ gain, pair @ gain, price(fee))


@dataclass(frozen=True)
class _Level:
    rows: np.ndarray
    h: np.ndarray
    available: np.ndarray
    second: np.ndarray
    future: np.ndarray
    remaining: np.ndarray
    child: np.ndarray


def _level(k):
    rows = np.flatnonzero(LEFT == k)
    h = STATES[rows, 0]
    pending = STATES[rows, 1:]
    available = pending > 0
    remaining = np.maximum(pending[:, None, :] - np.eye(2, dtype=np.int16), 0)
    # If two are pending this is the other type, including repeated types.
    second = np.minimum(remaining[:, :, 1], 1)
    if k == 1:
        empty = np.empty((0,), dtype=np.int16)
        return _Level(rows, h, available, second, empty, remaining, empty)
    future = NEXT[h].reshape(-1, 2, 3)
    child = ROW[future, remaining[:, :, 0, None], remaining[:, :, 1, None]]
    child = np.where(available[:, :, None], child, 0)
    if np.any(child < 0):
        raise ArithmeticError("missing reachable continuation")
    return _Level(rows, h, available, second, future, remaining, child)


_LEVELS = tuple(_level(k) for k in range(1, 5))
_BITS = np.array([4, 8, 16], dtype=np.uint8)


def _tree(gain, prob, terms, tolerance, mode):
    """Backward induction, either conditional or already mass-weighted.

    Without probabilities the input gains carry the mass of one exact
    history. Each child then contributes its own already weighted value.
    """
    mode = Look(mode)
    n = len(gain)
    code = np.zeros((n, 285), np.uint8)
    offers = np.zeros((n, 285, 2), dtype=gain.dtype)
    value = np.zeros((n, 285), dtype=gain.dtype)
    for k, s in enumerate(_LEVELS, 1):
        h = s.h
        threshold = tolerance[h]
        first = gain[:, h]
        bits = 0
        if k == 2:
            if terms is None:
                branch = gain[:, s.future, s.second[..., None]]
                if prob is not None:
                    branch = branch * prob[:, h]
            else:
                index = (slice(None), h[:, None], np.arange(2), s.second)
                first = terms.first[index]
                branch = terms.branch[index]
            yes = branch > threshold[None, :, None, None]
            bits = np.sum(yes * _BITS, axis=-1, dtype=np.uint8)
            if mode != Look.GREEDY:
                first = first + np.where(yes, branch, 0).sum(-1)
        elif k > 2 and mode != Look.GREEDY:
            if mode == Look.ONE:
                # After the first reply fix a set, pricing each remaining
                # item independently. Replan after the actual purchase.
                later = np.maximum(gain[:, s.future], 0)
                child = (later * s.remaining[None, :, :, None, :]).sum(-1)
            else:
                child = value[:, s.child]
            if prob is not None:
                child = child * prob[:, h]
            first = first + child.sum(-1)
        candidate = np.where(s.available, first, 0)
        best = np.maximum(0, candidate.max(-1))
        # Membership in a tie is relative to the maximum, including stop.
        choose2 = s.available[:, 0] & (best - candidate[..., 0] <= threshold)
        wanted = best > threshold
        action = np.where(choose2, 2, 3).astype(np.uint8)
        if k == 2:
            action |= np.where(choose2, bits[..., 0], bits[..., 1])
        code[:, s.rows] = np.where(wanted, action, 0)
        offers[:, s.rows] = candidate
        selected = np.where(choose2, candidate[..., 0], candidate[..., 1])
        value[:, s.rows] = np.where(wanted, selected, 0)
    validate_policy(code)
    return Plan(code, offers, value)


def solve(one, fee, terms=None, mode=Look.FULL):
    """Compile conditional predictions, optionally replacing the last pair.

    Offers and values for short lookaheads are those used to decide.
    Price the resulting work independently by physical execution.
    """
    one = _probabilities(one, (84, 2, 3))
    if terms is not None:
        if terms.fee != fee:
            raise ValueError("reprice the terms before changing the point fee")
        if mode != Look.FULL:
            raise ValueError("pair overrides require full planning")
        shape = (len(one), 28, 2, 2)
        for t, expected in [(terms.first, shape), (terms.branch, (*shape, 3))]:
            if t.shape != expected or not np.isfinite(t).all():
                raise ValueError("malformed pair prices")
    return _tree(one @ gains(fee), one, terms, np.full(84, 1.0e-11), mode)


def weighted(gain, tolerance=None, mode=Look.FULL):
    """Use signed products. Values keep the same units as the input gains."""
    gain = np.asarray(gain)
    if (
        gain.dtype not in (np.int64, np.float64)
        or gain.shape[1:] != (84, 2)
        or not gain.size
        or not np.isfinite(gain).all()
    ):
        raise ValueError("expected 84 histories and two finite weighted gains")
    if tolerance is None:
        tolerance = np.zeros(84, dtype=gain.dtype)
    if (
        tolerance.shape != (84,)
        or not np.isfinite(tolerance).all()
        or np.any(tolerance < 0)
    ):
        raise ValueError("invalid weighted tolerance")
    return _tree(gain, None, None, tolerance, mode)
