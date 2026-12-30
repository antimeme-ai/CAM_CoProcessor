"""Independent small invoices, exact fee ties and missing verification targets."""

import math
import unittest
from dataclasses import replace
from fractions import Fraction

from scripts.drift import chord, inputs, learning, ledger, outcomes, policy
from tests.test_drift_inputs import reading
from tests.test_drift_policy import row_at


def job(
    pair,
    d,
    *,
    run=1,
    want=False,
    eligible=True,
    observed=True,
    first=True,
    upper=False,
    forced=False,
    missing=False,
    base_verify=False,
    all_buy=False,
    alternate=False,
    zero=None,
    constant=False,
    sd=1.0,
    flip=False,
):
    """Offer an actual purchase to each always-buy rule and a selector."""
    template = row_at(run, pair, 1.0)
    s = template.session
    g = (
        s.access
        if first
        else replace(s.access, before=replace(s.access.before, ages=None))
    )
    h = replace(
        s.history,
        laser=None if forced else s.history.laser,
        plate=s.history.plate if first and eligible else None,
    )
    eligible = h.eligible
    assert not want or eligible
    receipt = inputs.Purchase(
        eligible,
        reading(1.0 if observed else None) if eligible else chord.WITHHELD,
        1.0 if observed and eligible else None,
    )
    sess = replace(s, history=h, access=g)
    base = base_verify or forced
    act = all_buy if observed and eligible else base
    matched = act if want else base
    flagged = base if not want else (act if zero is None else zero)
    verify = [
        forced,
        True,
        constant or forced,
        *([base] * 6),
        *([act] * 4),
        base,
        matched,
        want or base,
        base and not want,
        flagged,
        flagged if observed else base,
        matched,
        alternate if observed and want else base,
    ]
    methods = [policy.fixed(x) for x in verify]
    if flip and observed and eligible:
        for i in [9, 10, 11, 12] + ([14] if want else []):
            methods[i] = replace(methods[i], carry=True, check=True)
    mask = policy.bits(policy.EVERY) * int(eligible) + policy.bits(policy.SAME) * int(
        want
    )
    order = replace(
        template, session=sess, indication=receipt, choices=tuple(methods), paid=mask
    )
    anchor = (
        chord.Status.COORDINATE if d is None and not missing else chord.Status.VALUE
    )
    target = chord.Status.COORDINATE if missing else chord.Status.VALUE
    change = outcomes.Change(anchor, target, d, sd if d is not None else None)
    body = outcomes.Pair(s.trigger.visit, change, change, ())
    return outcomes.Record(
        outcomes.Trial(order, body),
        change,
        order.choices,
        d is not None or (not missing and not upper),
    )


def four():
    # Review 57. Use the zero-filled free control as another always-verify-on-flags.
    return [
        job(1, 7.0, want=True, all_buy=True, zero=True, flip=True),
        job(2, 2.75, want=True, all_buy=False, zero=True, flip=True),
        job(3, 0.0),
        job(4, 0.0),
    ]


def tied():
    return [
        job(n + 1, d, run=1 if n < 6 else 2, want=n in (0, 3), all_buy=n in (0, 3))
        for n, d in enumerate((5.25, 3.0, 3.0, 1.25, 3.0, 3.0, 3.0, 3.0, 3.0))
    ]


class Bills(unittest.TestCase):
    def test_receipt(self):
        q = ledger.compute(four(), False)
        self.assertEqual((q.n, q.runs, q.eligible, q.defined), (4, 1, 4, 4))
        for k, fee in (
            (0, 2.4375),
            (1, 3.0),
            (8, 2.4375),
            (12, 1.6875),
            (14, 1.5625),
            (15, 1.5),
            (16, 2.4375),
            (17, 1.5),
            (18, 1.625),
        ):
            self.assertEqual(q.methods[k].mean, fee)
        self.assertEqual(q.free, (15, 17))
        self.assertEqual(q.plain, (0, 2, 3, 4, 5, 6))
        self.assertEqual(q.constants, (0,))
        m = q.methods[14]
        self.assertEqual((m.attempts, m.checks, m.failed, m.first), (2, 1, 0, 4))
        self.assertEqual(m.every_fee, 1.8125)
        self.assertEqual(m.gross, 1.4375)
        self.assertEqual(m.regret, 0.125)
        self.assertEqual((m.low, m.high), (1.5625, 2.625))
        self.assertEqual(m.flexible, 2)
        self.assertEqual(m.spend, 0.125)
        self.assertEqual(q.methods[1].avoidable, 3)
        self.assertEqual(q.methods[0].missed, 1)
        self.assertEqual(q.methods[1].every_fee, 3.0)
        self.assertEqual(q.oracle, 1.4375)

    def test_equal_runs(self):
        t = tied()
        for rule in (False, True):
            q = ledger.compute(t, rule)
            a, b = q.methods[14], q.methods[8]
            self.assertEqual(a.mean, b.mean)
            self.assertEqual(a.mean, Fraction(3) + Fraction(1, 24 if rule else 18))
            self.assertEqual(a.spend, Fraction(1, 24 if rule else 18))
            self.assertEqual(q.constants, (1,))
            self.assertEqual(a.regret, Fraction(2.25) / (12 if rule else 9))
            self.assertEqual(a.avoidable, 1)
            self.assertEqual(b.missed, 1)
            self.assertEqual(q.common.effective(), 2 if rule else Fraction(9, 5))
            self.assertEqual(q.common.effective(lambda r: r.bills[14].bought), 1)
            self.assertIsNone(q.common.effective(lambda r: r.bills[1].bought))
            subtle = [job(1, 3.0), job(2, math.nextafter(3.0, math.inf))]
            val = ledger.compute(subtle, rule)
            self.assertEqual(val.constants, (1,))
            self.assertEqual(val.free, (1,))
            self.assertGreater(val.methods[0].mean, 3)
            self.assertEqual(float(val.methods[0].mean), 3.0)

    def test_missing(self):
        data = [
            job(1, 10.0, run=1, want=True, all_buy=True),
            job(2, None, run=1, upper=True, want=True, all_buy=True),
        ]
        q = ledger.compute(data, True)
        a, b = q.methods[14], q.methods[8]
        self.assertEqual(q.n, 1)
        self.assertEqual((a.individual_n, b.individual_n), (2, 1))
        self.assertEqual(a.individual, 3.25)
        self.assertEqual(b.mean - a.mean, 6.75)
        self.assertEqual(q.defined, 1)
        self.assertEqual((a.regret, b.regret), (0.25, 7.0))
        rows = [
            job(1, None, forced=True),
            job(2, 8.0, run=2, forced=True),
            job(3, None, missing=True, run=2, want=True, observed=False),
            job(4, 3.0, run=3, want=True, observed=False),
            job(5, 4.0, run=3, eligible=False),
            job(6, 1.0, run=3, first=False),
        ]
        q = ledger.compute(rows, True)
        m = q.methods[14]
        self.assertEqual((q.n, q.defined, q.runs), (5, 4, 3))
        self.assertEqual((m.attempts, m.checks, m.failed, m.first), (2, 2, 2, 5))
        self.assertEqual(
            (m.unscored, m.lost_checks, m.lost_fees, m.lost_first), (1, 0, 0.25, 0.25)
        )
        self.assertEqual(m.mean, (3 + 3 + Fraction(33, 12)) / 3)
        self.assertEqual(m.every_fee - m.mean, Fraction(2, 9))
        self.assertEqual(m.regret, Fraction(5, 24))
        self.assertEqual(q.oracle, (3 + Fraction(7, 3)) / 2)
        self.assertEqual(q.methods[1].lost_checks, 1)
        self.assertEqual(q.methods[1].lost_fees, 0)
        self.assertEqual(q.methods[1].lost_first, 0)
        self.assertEqual((m.missed, m.avoidable), (1, 0))
        self.assertEqual(q.methods[1].avoidable, 2)

    def test_reweight_errors(self):
        rows = [
            job(1, 2.0, run=1),
            job(2, 8.0, run=2),
            job(3, -2.0, run=2, eligible=False),
            job(4, 4.0, run=2),
        ]
        for t, r in enumerate(rows):
            choices = list(r.choices)
            choices[9] = replace(choices[9], forecast=learning.Forecast(2.0, -2.0))
            if t != 3:
                choices[10] = replace(choices[10], forecast=learning.Forecast(1.0, 1.0))
                choices[11] = replace(
                    choices[11], forecast=learning.Forecast(3.0, -4.0)
                )
            rows[t] = replace(r, choices=tuple(choices))
        q = ledger.compute(rows, True)
        r = q.methods[9]
        self.assertEqual((r.forecasts, r.matched), (4, 2))
        self.assertAlmostEqual(r.signed, 2 + 8 / 3)
        self.assertAlmostEqual(r.risk, 4 / 3)
        self.assertEqual((r.matched_signed, r.matched_risk), (7.0, 3.0))
        self.assertEqual(q.methods[10].matched_signed, 4.0)
        self.assertEqual(q.methods[11].matched_risk, 3.0)
        self.assertIsNone(q.methods[0].signed)
        self.assertEqual(q.methods[14].matched, 0)

    def test_absence(self):
        for rows in ([], [job(1, None, missing=True, want=True, all_buy=True)]):
            q = ledger.compute(rows, True)
            self.assertEqual((q.constants, q.free, q.plain), ((), (), ()))
            self.assertIsNone(q.common.effective())
            self.assertIsNone(q.oracle)
            for m in q.methods:
                self.assertIsNone(m.mean)
                self.assertIsNone(m.regret)
                self.assertIsNone(m.individual)
                self.assertEqual(m.unscored, len(rows))
        q = ledger.compute([job(1, None, forced=True)], False)
        self.assertEqual(q.methods[14].mean, 3)
        self.assertIsNone(q.methods[14].regret)
        self.assertEqual(q.constants, (0, 1))
        self.assertIsNone(q.oracle)

    def test_missing_slope_is_not_an_observation_of_that_slope(self):
        from types import SimpleNamespace

        from scripts.drift import issue
        from tests.test_drift_issue import Sequence
        from tests.test_drift_learning import example
        from tests.test_drift_outcomes import Measured

        for month, x, matched in [(202312, 1.0, 0), (202311, 0.0, 0), (202311, 1.0, 1)]:
            model = learning.fit([example(1, x, 4.0, month=month)])
            f = issue.predict(Sequence(), 0, model)
            study = SimpleNamespace(actions=lambda flow=f: ((0, r) for r in flow.rows))
            ev = outcomes.join(study, outcomes.capture(Measured()))
            q = ledger.compute(outcomes.select(ev.grid[0, 3, 1], False, 0), False)
            for k in (9, 10, 11):
                self.assertEqual(q.methods[k].matched, matched)
                self.assertEqual(q.methods[k].forecasts, 2)
            if not matched:
                self.assertIsNone(q.methods[11].matched_signed)
                self.assertIsNone(q.methods[11].matched_risk)
