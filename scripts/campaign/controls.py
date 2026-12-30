"""Unfitted schedules and evaluator-only, population-informed plans."""

from enum import IntEnum
from functools import lru_cache

import numpy as np

from . import exact, logs, plans, population
from .layout import COUNTS, NEXT, STATES, validate_policy


def _next(h, pending, rule, fee):
    if rule == logs.Rule.DIRECT:
        return 0
    counts = COUNTS[h].reshape(2, 3)
    seen = counts.sum(1)
    original = seen + pending
    for j in sorted((0, 1), key=lambda j: -original[j]):
        if not pending[j]:
            continue
        if rule == logs.Rule.FULL:
            return j + 2
        if original[j] < 2:
            continue
        if not counts[j, 0]:
            return j + 2
        if (
            original[j] == 4
            and counts[j, 0] == 1
            and (seen[j] == 3 or (seen[j] == 2 and fee == 13))
        ):
            return j + 2
    return 0


@lru_cache(maxsize=6)
def schedule(rule, fee):
    """Policies with an order-independent continuation on reachable histories."""
    rule = logs.Rule(rule)
    fee = logs.price(fee)
    if rule not in (logs.Rule.DIRECT, logs.Rule.FULL, logs.Rule.PRODUCTIVE):
        raise ValueError("use the ordered logger for triple-specific schedules")
    code = np.zeros(285, np.uint8)
    for i, (h, a, b) in enumerate(STATES):
        pending = np.array([a, b])
        action = _next(h, pending, rule, fee)
        code[i] = action
        if action and a + b == 2:
            pending[action - 2] -= 1
            for reply in range(3):
                child = NEXT[h, 3 * (action - 2) + reply]
                if _next(child, pending, rule, fee):
                    code[i] |= 4 << reply
    validate_policy(code)
    code.flags.writeable = False
    return code


class Know(IntEnum):
    OPTIMAL = 0
    GREEDY = 1
    ONE = 2
    MERGED = 3
    REDRAW = 4


def informed(law, fee, which):
    """The eight unlabelled slots are used only for informed evaluation."""
    which = Know(which)
    if which <= Know.ONE:
        return exact.oracle(law, fee, plans.Look(int(which)))
    counts = population._check(law).astype(np.int64)
    if which == Know.MERGED:
        low = counts[:, :, 0]
        weights = np.stack((2 * low, 100 - low, 100 - low), axis=-1).reshape(8, 6)
        mass = exact._products(weights, 200)
    else:
        mass = exact._products(counts.sum(0).reshape(1, 6), 800)
    return exact._solve(mass, fee, plans.Look.FULL)
