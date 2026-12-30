"""Fixed task contrasts, including the conjunctive case for a pair encoder."""

from dataclasses import dataclass

import numpy as np

from . import economics, records, registry, scores, sealed, statistics
from .registry import PRIMARY, RIVALS, Arm, Method, Model, View


def variants(n):
    """Match complete to shared, and interventions to their intact versions."""
    other = scores.paired(n)
    methods = registry.methods(n)
    keys = {m.key: k for k, m in enumerate(methods)}
    pairs = []
    for i, x in enumerate(methods):
        j = other[sealed.where(n, x)[0]]
        if j >= 0:
            pairs.append((i, keys[sealed.axis(n)[j][0]]))
    return np.array(pairs, int).T


def learned(n):
    """Secondary contrasts to a fit already trained on productive work."""
    methods = registry.methods(n)
    return np.array(
        [
            (i, methods.index(Model(x.model.arm, 2).method()))
            for i, x in enumerate(methods)
            if x.view == View.COMPLETE
            and Arm.MIX1 <= x.model.arm <= Arm.GRID
            and x.model.source != 2
        ],
        int,
    ).T


@dataclass(frozen=True)
class Matched:
    methods: np.ndarray
    ref: np.ndarray
    paired: statistics.Paired
    bill: economics.Recovery


@dataclass(frozen=True)
class Assessment:
    split: int
    family: int
    n: int
    fee: int
    draw: int
    panel: statistics.Panel
    mean: np.ndarray
    direct: statistics.Paired
    productive: statistics.Paired
    regret: statistics.Paired
    primary: statistics.Paired
    share: np.ndarray
    bill: economics.Recovery
    variants: Matched
    training: Matched


def assess(c, fee, draw):
    x = c.panel(fee, draw)
    ids = c.methods.index
    direct = ids(Model(Arm.DIRECT).method())
    productive = ids(Model(Arm.PRODUCTIVE).method())
    j = ids(PRIMARY)
    q = statistics._integer(x.cash)

    def vs(a, b):
        return statistics.paired(q[:, a] - q[:, b], x.den, c.samples)

    def match(indices):
        a, b = indices
        upfront = (
            statistics._integer(x.initial)[:, a] - statistics._integer(x.initial)[:, b]
        ) * (x.den // x.initial_den)
        bill = economics.recover(upfront, q[:, a] - q[:, b], x.den)
        return Matched(a, b, vs(a, b), bill)

    each = slice(None)
    return Assessment(
        c.split,
        c.family,
        c.n,
        fee,
        draw,
        x,
        (q.sum(0) / (len(q) * x.den)).astype(float),
        vs(each, [direct]),
        vs(each, [productive]),
        vs([x.opportunity], each),
        vs([j], each),
        statistics.recovery(q, direct, x.opportunity),
        economics.against(x, productive),
        match(variants(c.n)),
        match(learned(c.n)),
    )


@dataclass(frozen=True)
class Condition:
    family: int
    rival: Method
    mean: float
    low: float
    high: float
    transfer: float

    @property
    def passes(self):
        return bool(self.low > 0 and self.transfer > 0)


def conditions(a, b):
    if (
        a.n != 512
        or b.n != 512
        or a.split != b.split
        or a.family != b.family
        or a.draw != 0
        or b.draw != 0
        or (a.fee, b.fee) != (13, 14)
    ):
        raise ValueError("use a matched pair of primary comparisons")
    rows = []
    for rival in RIVALS:
        i = registry.methods(512).index(rival)
        t = a.primary
        rows.append(
            Condition(
                a.family, rival, t.mean[i], t.low[i], t.high[i], b.primary.mean[i]
            )
        )
    return tuple(rows)


def promote(rows, failures, panel):
    required = {(f, r) for f in (0, 1) for r in RIVALS}
    if (
        len(rows) != len(required)
        or {(x.family, x.rival) for x in rows} != required
        or failures < 0
        or any(
            not np.isfinite([x.mean, x.low, x.high, x.transfer]).all() or x.low > x.high
            for x in rows
        )
    ):
        raise ValueError("incomplete or invalid promotion check")
    return bool(
        records.Panel(panel) == records.Panel.COMPARISON
        and failures == 0
        and all(x.passes for x in rows)
    )


@dataclass(frozen=True)
class Transfer:
    bill: statistics.Paired
    at_new: statistics.Paired
    at_old: statistics.Paired


def point_counts(c, draw):
    """Integer sums over the same tasks and starts, half the cash denominator."""
    den = scores.DEN[draw]
    # The largest numerator is 8*4000**4 < 2**51. The neighboring
    # integers remain distinguishable through a float64 round trip.
    p = c.sheet.value[:, :, draw, :, scores.Metric.POINTS]
    num = np.rint(p * den).astype(np.int64)
    if np.any(p < 4) or np.any(p > 8) or np.any(num / den != p):
        raise ValueError("could not restore the exact point count")
    totals = []
    for m in c.methods:
        ids = sealed.where(c.n, m)
        by_task = num[:, :, ids].reshape(c.tasks, c.repeats, 2, -1)
        totals.append(by_task.sum((1, 3)) * (3 // m.model.starts))
    return np.stack(totals, axis=-1)


def adaptation(c, draw):
    """Price the same two policies at both fees. Positive favors the second."""
    old = c.panel(13, draw)
    new = c.panel(14, draw)
    points = point_counts(c, draw)
    delta = statistics._integer(new.cash) - statistics._integer(old.cash)
    return Transfer(
        *(
            statistics.paired(x, old.den, c.samples)
            for x in (delta, delta + points[:, 0], delta + points[:, 1])
        )
    )
