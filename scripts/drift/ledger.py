"""Exact accounting for the value of the information in one comparison."""

from __future__ import annotations

import math
from collections import Counter
from collections.abc import Callable, Sequence
from dataclasses import dataclass
from fractions import Fraction

from . import chord, outcomes, policy

Amount = Fraction | None


@dataclass(frozen=True, slots=True)
class Bill:
    verify: bool
    bought: bool
    first: bool
    action: int | None
    fee: int
    anchor: int
    total: int | None
    low: int | None
    high: int | None


@dataclass(frozen=True, slots=True)
class Case:
    record: outcomes.Record
    run: int
    d: int | None
    scale: int | None
    c: int
    p: int
    oracle: int | None
    eligible: bool
    success: bool
    bills: tuple[Bill, ...]


def _integer(x: float | None, unit: int) -> int | None:
    if x is None:
        return None
    n, d = x.as_integer_ratio()
    if unit % d:
        raise ValueError("unrepresentable amount")
    return n * (unit // d)


def _costs(r: outcomes.Record, unit: int) -> Case:
    a = r.action
    d = None if r.value.y is None else _integer(abs(r.value.y), unit)
    scale = _integer(r.value.scale, unit)
    c, p = a.c * unit, _integer(a.p, unit)
    bills = []
    for k, choice in enumerate(r.choices):
        bought = a.bought(k)
        first = k >= 7 and a.session.access.before.offered
        fee = p * int(bought)
        price = p * int(first)
        verify = choice.verify
        action = total = lo = hi = None
        if r.scorable(k):
            action = c if verify else d
            total = action + fee
            lo = hi = total
            if choice.carry and choice.check and d is not None:
                lo = min(c, d) + fee
                hi = max(c, d) + fee
        elif r.common:
            raise ValueError("action not comparable")
        bills.append(Bill(verify, bought, first, action, fee, price, total, lo, hi))
    return Case(
        r,
        r.run,
        d,
        scale,
        c,
        p,
        None if d is None else min(d, c),
        a.session.history.eligible,
        a.indication.value is not None,
        tuple(bills),
    )


@dataclass(frozen=True, slots=True)
class Mass:
    """Integer weights on this metric's own rows. Rebuild on every exclusion."""

    items: tuple[tuple[int, Case], ...]
    unit: int
    total: int
    equal: bool

    @classmethod
    def from_rows(cls, rows: Sequence[Case], unit: int, equal: bool):
        runs = Counter(r.run for r in rows)
        base = math.lcm(*runs.values()) if equal else 1
        items = tuple((base // runs[r.run] if equal else 1, r) for r in rows)
        return cls(items, unit, sum(w for w, _ in items), equal)

    def __len__(self):
        return len(self.items)

    def where(self, include: Callable[[Case], bool]) -> Mass:
        subset = [r for w, r in self.items if include(r)]
        return (
            self
            if len(subset) == len(self)
            else Mass.from_rows(subset, self.unit, self.equal)
        )

    def amount(self, value: Callable[[Case], int]) -> Amount:
        if not self.total:
            return None
        return Fraction(
            sum(w * value(r) for w, r in self.items), self.unit * self.total
        )

    def rate(self, include: Callable[[Case], bool]) -> Amount:
        if not self.total:
            return None
        return Fraction(sum(w for w, r in self.items if include(r)), self.total)

    def effective(self, include: Callable[[Case], bool] | None = None) -> Amount:
        # Keep the scored denominator's original masses for these contributions.
        runs = Counter()
        for w, r in self.items:
            if include is None or include(r):
                runs[r.run] += w
        if not runs:
            return None
        return Fraction(sum(runs.values()) ** 2, sum(x * x for x in runs.values()))

    def estimate(self, value: Callable[[Case], float]) -> float | None:
        if not self.total:
            return None
        return chord.finite(math.fsum(w * value(r) for w, r in self.items) / self.total)


@dataclass(frozen=True, slots=True)
class Method:
    attempts: int
    checks: int
    failed: int
    first: int
    unscored: int
    lost_checks: int
    lost_reads: int
    lost_fees: Fraction
    lost_first: Fraction
    individual_n: int
    individual: Amount
    purchases: int
    verified: int
    flexible: int
    uncertain: int
    missed: int
    avoidable: int
    gross: Amount
    spend: Amount
    mean: Amount
    every_fee: Amount
    regret: Amount
    low: Amount
    high: Amount
    forecasts: int
    signed: float | None
    risk: float | None
    matched: int
    matched_signed: float | None
    matched_risk: float | None


def _errors(pop: Mass, k: int):
    def signed(r: Case):
        return abs(r.record.choices[k].forecast.signed - r.record.value.y)

    def risk(r: Case):
        return abs(r.record.choices[k].forecast.risk - abs(r.record.value.y))

    return len(pop), pop.estimate(signed), pop.estimate(risk)


def _method(
    k: int, all_rows: Mass, common: Mass, defined: Mass, slopes: Mass
) -> Method:
    lost = [r.bills[k] for _, r in all_rows.items if r.bills[k].total is None]
    individual = all_rows.where(lambda r: r.bills[k].total is not None)
    if len(common) == len(individual):
        individual = common
    errors = defined.where(lambda r: r.record.choices[k].forecast is not None)
    checks = [r.bills[k] for _, r in all_rows.items]
    return Method(
        sum(a.bought for a in checks),
        sum(a.verify for a in checks),
        sum(r.bills[k].bought and not r.success for _, r in all_rows.items),
        sum(a.first for a in checks),
        len(lost),
        sum(a.verify for a in lost),
        sum(a.bought for a in lost),
        Fraction(sum(a.fee for a in lost), common.unit),
        Fraction(sum(a.anchor for a in lost), common.unit),
        len(individual),
        individual.amount(lambda r: r.bills[k].total),
        sum(r.bills[k].bought for _, r in common.items),
        sum(r.bills[k].verify for _, r in common.items),
        sum(
            r.record.choices[k].check and r.record.choices[k].carry
            for _, r in common.items
        ),
        sum(r.record.choices[k].uncertain for _, r in common.items),
        sum(not r.bills[k].verify and r.d > r.c for _, r in defined.items),
        sum(r.bills[k].verify and r.d <= r.c for _, r in defined.items),
        common.amount(lambda r: r.bills[k].action),
        common.amount(lambda r: r.bills[k].fee),
        common.amount(lambda r: r.bills[k].total),
        common.amount(lambda r: r.bills[k].total + r.bills[k].anchor),
        defined.amount(lambda r: r.bills[k].total - r.oracle),
        common.amount(lambda r: r.bills[k].low),
        common.amount(lambda r: r.bills[k].high),
        *_errors(errors, k),
        *(_errors(slopes, k) if 9 <= k <= 11 else (0, None, None)),
    )


@dataclass(frozen=True, slots=True)
class Ledger:
    scheduled: int
    common: Mass
    n: int
    runs: int
    eligible: int
    defined: int
    oracle: Amount
    methods: tuple[Method, ...]
    free: tuple[int, ...]
    plain: tuple[int, ...]
    constants: tuple[int, ...]


def compute(records: Sequence[outcomes.Record], equal: bool) -> Ledger:
    # Quarter-unit lookup fees and binary64 values all have power-of-two
    # denominators. No rounding of any individual cost or weighted mean.
    unit = max(
        [4]
        + [
            v.as_integer_ratio()[1]
            for r in records
            for v in (r.value.y, r.value.scale)
            if v is not None
        ]
    )
    all_rows = Mass.from_rows([_costs(r, unit) for r in records], unit, equal)
    common = all_rows.where(lambda r: r.record.common)
    defined = common.where(lambda r: r.d is not None)
    slopes = defined.where(
        lambda r: (
            r.success
            and r.record.action.slopes_defined
            and all(r.record.choices[k].forecast is not None for k in (9, 10, 11))
        )
    )
    methods = tuple(
        _method(k, all_rows, common, defined, slopes) for k in range(policy.COUNT)
    )

    def best(candidates):
        if not common:
            return ()
        amount = min(methods[k].mean for k in candidates)
        return tuple(k for k in candidates if methods[k].mean == amount)

    return Ledger(
        len(records),
        common,
        len(common),
        len({r.run for _, r in common.items}),
        sum(r.eligible for _, r in common.items),
        len(defined),
        defined.amount(lambda r: r.oracle),
        methods,
        best(policy.FREE),
        best(range(7)),
        best((0, 1)),
    )
