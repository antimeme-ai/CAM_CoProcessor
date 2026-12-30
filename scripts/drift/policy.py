"""Select all purchases for one decision before reading a fresh result."""

from __future__ import annotations

import math
from collections import defaultdict
from collections.abc import Iterable
from dataclasses import dataclass, replace
from itertools import pairwise

import numpy as np

from . import chord, source
from .inputs import History, Purchase, Q, Session, buy
from .learning import FEES, Fit, Forecast, Measures

PRICES = (0.0, 0.25, 0.5)
COUNT = 21
PRIMARY = 14
FREE = (*range(9), 15, 16, 17)
EVERY = (9, 10, 11, 12)
SAME = (PRIMARY, 18, 19, 20)


def bits(methods: Iterable[int]) -> int:
    return sum(1 << j for j in methods)


@dataclass(frozen=True, slots=True)
class Decision:
    verify: bool
    forecast: Forecast | None
    # Possible actions under an independent ±2 ppm change on this pair.
    carry: bool
    check: bool
    uncertain: bool = False


def fixed(verify: bool) -> Decision:
    return Decision(verify, None, not verify, verify)


def threshold(f: Forecast, c: int, alternatives: Iterable[float] = ()) -> Decision:
    values = (f.risk, *alternatives)
    return Decision(f.risk > c, f, min(values) <= c, max(values) > c)


@dataclass(frozen=True, slots=True)
class Request:
    c: int
    p: float
    paid: int
    initial: tuple[Decision, ...]


def propose(model: Fit, h: History, j: int, price: float) -> Request:
    """The entire interface for purchasing any new results."""
    c = FEES[j]
    if h.forced:
        return Request(c, price, 0, (fixed(True),) * COUNT)
    m = model.measures
    constant, *rivals = m.base(h)
    matched = threshold(m.matched(h), c)
    action = [
        fixed(False),
        fixed(True),
        replace(fixed(m.better_constant[j]), forecast=constant),
        fixed(h.cadence),
        *(threshold(r, c) for r in rivals),
        *(matched,) * (COUNT - 8),
    ]
    paid = 0
    if h.eligible:
        paid = bits(EVERY)
        if model.mean_gain[j] > price:
            paid |= 1 << 13
        if model.predict_gain(h)[j] > price:
            paid |= bits(SAME)
            action[15] = fixed(True)
            action[16] = fixed(False)
            action[17] = threshold(m.after(h, 0.0), c)
    # The two fixed rules have no numerical estimate on flagged cases.
    # Do not mix the unflagged estimate into their error means either.
    for k in (15, 16):
        action[k] = fixed(action[k].verify)
    return Request(c, price, paid, tuple(action))


def _knots(m: Measures, x: float) -> tuple[float, ...]:
    """The risk is affine on these pieces until clamped from below at 0."""
    lo, hi = x - 2.0, x + 2.0
    values = {lo, x, hi, 0.0}
    if m.fresh is not None:
        values.update(m.fresh.knots(-2))
        for t in m.fresh.knots(-1):
            if t >= 0.0:
                values.update((t, -t))
    return tuple(sorted(t for t in values if lo <= t <= hi and t != x))


def _one_side(
    m: Measures, h: History, lo: float, hi: float, c: int, verify: bool, depth: int = 0
) -> bool:
    # Within one sign interval both raw inputs are monotone. Bound the dot
    # product using the two clipped coordinate ranges independently. This
    # also covers a cancellation which rounds differently between knots.
    model = m.fresh
    z = np.stack([model.transform(h.features(Q, t)) for t in (lo, hi)])
    ends = z * model.coefficients[:, 0]
    offset = float(model.intercept[0])
    magnitude = abs(offset) + math.fsum(np.max(np.abs(ends), axis=0))
    guard = 128 * math.ulp(magnitude)
    if verify:
        apart = math.fsum([offset, *ends.min(axis=0)]) - guard > c
    else:
        apart = math.fsum([offset, *ends.max(axis=0)]) + guard <= c
    if apart:
        return True
    mid = lo + (hi - lo) * 0.5
    if depth >= 12 or not lo < mid < hi:
        return False
    return _one_side(m, h, lo, mid, c, verify, depth + 1) and _one_side(
        m, h, mid, hi, c, verify, depth + 1
    )


def informed(m: Measures, h: History, x: float, c: int) -> Decision:
    knots = _knots(m, x)
    result = threshold(m.after(h, x), c, (m.after(h, t).risk for t in knots))
    if (result.carry and result.check) or m.fresh is None:
        return result
    model = m.fresh
    if not any(model.coefficients[:, 0][np.flatnonzero(model.keep) >= Q - 2]):
        return result
    for lo, hi in pairwise(sorted((*knots, x))):
        if not _one_side(m, h, lo, hi, c, result.verify):
            return replace(result, carry=True, check=True, uncertain=True)
    return result


def _line(beta: float | None, x: float, c: int, backup: Decision) -> Decision:
    if beta is None:
        return backup
    y = chord.finite(beta * x)
    lo, hi = abs(beta) * max(0.0, abs(x) - 2.0), abs(beta) * (abs(x) + 2.0)
    return threshold(Forecast(abs(y), y), c, (chord.finite(lo), chord.finite(hi)))


@dataclass(frozen=True, slots=True)
class Result:
    session: Session
    indication: Purchase
    c: int
    p: float
    paid: int
    choices: tuple[Decision, ...]
    slopes_defined: bool
    donor_run: int = 0
    alternate: Decision | None = None

    def bought(self, k: int) -> bool:
        return bool(self.paid & (1 << k))

    def choose(self, k: int, omit: int = 0) -> Decision:
        if k == 20 and self.bought(20) and self.indication.value is not None:
            if not self.donor_run:
                raise ValueError("the retrospective decision is still pending")
            if omit and omit == self.donor_run:
                if self.alternate is None:
                    raise ValueError("receiver and donor would both be absent")
                return self.alternate
        return self.choices[k]


def _complete(m: Measures, s: Session, r: Purchase, q: Request) -> Result:
    responses = list(q.initial)
    if r.charged != bool(q.paid):
        raise ValueError("wrong acquisition status")
    if r.value is not None:
        h, x, c = s.history, r.value, q.c
        for k, beta in zip((9, 10, 11), (-1.0, m.slope, m.november), strict=True):
            responses[k] = _line(beta, x, c, q.initial[k])
        responses[12] = informed(m, h, x, c)
        if q.paid & (1 << 13):
            responses[13] = responses[12]
        if q.paid & (1 << PRIMARY):
            responses[14] = responses[12]
            responses[18] = q.initial[17]
            ratio = x / (1.0 + h.plate / 1.0e6)
            responses[19] = threshold(m.after(h, ratio), c)
            # Do not fill the mismatch until all flags are fixed. Methods
            # 0–19 and the purchase decisions can never consume its result.
    return Result(
        s,
        r,
        q.c,
        q.p,
        q.paid,
        tuple(responses),
        m.slope is not None and m.november is not None,
    )


def act(data: source.Archive, s: Session, model: Fit) -> list[Result]:
    pending = [
        propose(model, s.history, j, p) for j in range(len(FEES)) for p in PRICES
    ]
    # The always-buy comparator ensures one real acquisition covers all
    # prices on every eligible pair. Each policy has its own accounting.
    reading = buy(data, s, any(q.paid for q in pending))
    return [_complete(model.measures, s, reading, q) for q in pending]


def rotate(rows: list[Result], m: Measures) -> list[Result]:
    """Rotate only valid paid changes within calendar month and fee pair.

    If a run is later deleted, a remaining receiver either keeps its given
    donor or uses the preissued action with that donor's whole run removed.
    """
    pop = defaultdict(list)
    used = set()
    out = list(rows)
    for index, row in enumerate(rows):
        v = row.session.trigger.visit
        key = (v.pair, row.c, row.p)
        if key in used:
            raise ValueError("repeated decision")
        used.add(key)
        if row.bought(20) and row.indication.value is not None:
            pop[(v.month, row.c, row.p)].append((v.pair, v.run, index))
    for group in pop.values():
        group.sort()
        for j, (_, run, index) in enumerate(group):
            row = rows[index]
            _, donor, other = group[(j + 1) % len(group)]

            def prediction(k: int, receiver=row) -> Decision:
                return threshold(
                    m.after(receiver.session.history, rows[k].indication.value),
                    receiver.c,
                )

            a = prediction(other)
            alternative = None
            if run != donor:
                for shift in range(2, len(group) + 1):
                    _, next_run, k = group[(j + shift) % len(group)]
                    if next_run != donor:
                        alternative = prediction(k)
                        break
                if alternative is None:
                    raise ValueError("no donor after removing a different run")
            out[index] = replace(
                row,
                choices=(*row.choices[:20], a),
                donor_run=donor,
                alternate=alternative,
            )
    return out
