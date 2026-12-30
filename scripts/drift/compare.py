"""What the selector bought, what it left, and the limits of either choice."""

from __future__ import annotations

from dataclasses import dataclass

from . import policy
from .ledger import Amount, Case, Ledger, Mass

K = policy.PRIMARY


@dataclass(frozen=True, slots=True)
class Margin:
    to_verify: int
    to_carry: int
    helpful: int
    hurtful: int
    neutral: int
    gain: int
    harm: int
    tie: int
    by_verify: Amount
    by_carry: Amount
    fee: Amount
    mean: Amount
    every_fee: Amount
    missing_changes: int
    covered: Amount
    hidden_low: Amount
    hidden_high: Amount
    input_low: Amount
    input_high: Amount


def _hidden(r: Case, k: int, upper: bool) -> int:
    # Larger |y| helps a verifier relative to a carrier. The minimum
    # absolute change can be interior to the allowed signed interval.
    a, b = r.bills[K], r.bills[k]
    sign = int(a.verify) - int(b.verify)
    d = r.d + r.scale if upper == (sign > 0) else max(0, r.d - r.scale)
    return sign * (d - r.c) + b.fee - a.fee


def _input(r: Case, k: int, upper: bool) -> int:
    a, b = r.bills[K], r.bills[k]
    if k == 12 and a.bought:
        # The two actions respond to the very same indication.
        return 0
    return b.high - a.low if upper else b.low - a.high


def _margin(rows: Mass, known: Mass, k: int) -> Margin:
    gross = []
    paid = []
    to_verify = to_carry = missing = 0
    for _, r in rows.items:
        a, b = r.bills[K], r.bills[k]
        gross.append(b.action - a.action)
        paid.append(b.total - a.total)
        to_verify += a.verify and not b.verify
        to_carry += b.verify and not a.verify
        missing += a.verify != b.verify and r.scale is None
    check = rows.amount(
        lambda r: (r.bills[k].action - r.bills[K].action) if r.bills[K].verify else 0
    )
    carry = rows.amount(
        lambda r: (
            (r.bills[k].action - r.bills[K].action) if not r.bills[K].verify else 0
        )
    )
    fee = rows.amount(lambda r: r.bills[k].fee - r.bills[K].fee)
    net = rows.amount(lambda r: r.bills[k].total - r.bills[K].total)
    both = rows.amount(
        lambda r: (
            r.bills[k].total + r.bills[k].anchor - r.bills[K].total - r.bills[K].anchor
        )
    )
    if rows and check + carry + fee != net:
        raise ValueError("unbalanced difference")
    perturb = k in policy.FREE or k == 12
    return Margin(
        to_verify,
        to_carry,
        sum(d > 0 for d in gross),
        sum(d < 0 for d in gross),
        gross.count(0),
        sum(d > 0 for d in paid),
        sum(d < 0 for d in paid),
        paid.count(0),
        check,
        carry,
        fee,
        net,
        both,
        missing,
        known.amount(lambda r: r.bills[k].total - r.bills[K].total),
        known.amount(lambda r: _hidden(r, k, False)),
        known.amount(lambda r: _hidden(r, k, True)),
        rows.amount(lambda r: _input(r, k, False)) if perturb else None,
        rows.amount(lambda r: _input(r, k, True)) if perturb else None,
    )


@dataclass(frozen=True, slots=True)
class Comparison:
    work: Amount
    purchases: Amount
    actions: Amount
    known: int
    rate: Amount
    best_free: Amount
    additional: Amount
    neither: Amount
    benefit: Amount
    paid: Amount
    avoided: Amount
    forgone: Amount
    best_selector: Amount
    best_perfect: Amount
    best_valid: Amount
    value_selector: Amount
    value_perfect: Amount
    value_valid: Amount
    versus: tuple[Margin, ...]


def _opportunity(r: Case) -> int:
    return r.bills[8].action - r.bills[12].action


def _ceiling(r: Case) -> int:
    if not r.eligible or r.oracle is None:
        return 0
    return max(0, r.bills[8].action - r.oracle - r.p)


def analyze(q: Ledger) -> Comparison:
    rows = q.common
    known = rows.where(lambda r: r.scale is not None)
    for _, r in rows.items:
        first = r.bills[K]
        enacted = 12 if first.bought else 8
        if (
            first.verify != r.bills[enacted].verify
            or r.bills[12].bought != r.eligible
            or (first.bought and not r.eligible)
        ):
            raise ValueError("purchase and executed action disagree")
    margins = tuple(_margin(rows, known, k) for k in range(policy.COUNT))
    rate = rows.rate(lambda r: r.bills[K].bought)
    free = margins[q.free[0]].mean if q.free else None
    neither = margins[q.plain[0]].every_fee if q.plain else None
    benefit = rows.amount(lambda r: _opportunity(r) if r.bills[K].bought else 0)
    paid = q.methods[K].spend
    avoid = rows.amount(lambda r: r.bills[12].fee - r.bills[K].fee)
    missed = rows.amount(lambda r: 0 if r.bills[K].bought else _opportunity(r))
    if rows and (
        benefit - paid != margins[8].mean
        or avoid - missed != margins[12].mean
        or margins[15].by_carry - paid != margins[15].mean
        or margins[16].by_verify - paid != margins[16].mean
    ):
        raise ValueError("inconsistent pricing of purchase or decline")
    best = rows.amount(lambda r: max(0, _opportunity(r) - r.p) if r.eligible else 0)
    perfect = rows.amount(_ceiling)
    valid = rows.amount(lambda r: _ceiling(r) if r.success else 0)

    def versus_free(saving):
        return None if saving is None else saving + free - margins[8].mean

    return Comparison(
        rows.effective(),
        rows.effective(lambda r: r.bills[K].bought),
        rows.effective(lambda r: r.bills[K].verify != r.bills[8].verify),
        len(known),
        rate,
        free,
        free / rate if rate else None,
        neither,
        benefit,
        paid,
        avoid,
        missed,
        best,
        perfect,
        valid,
        versus_free(best),
        versus_free(perfect),
        versus_free(valid),
        margins,
    )
