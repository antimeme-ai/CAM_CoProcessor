"""Pay before looking. Check branches, interior breakpoints and deleted donors."""

import math
import unittest
from dataclasses import replace
from types import SimpleNamespace
from unittest.mock import patch

from scripts.drift import inputs, learning
from scripts.drift import policy as p
from tests.test_drift_inputs import Stream, take
from tests.test_drift_learning import example, history


def forecast():
    rows = [example(1, 1.0, 2.5), example(1, 2.0, 4.5)]
    m = learning.fit(rows).measures
    return SimpleNamespace(
        measures=m, mean_gain=(0.0, 0.25, 0.1), predict_gain=lambda h: (-0.2, 0.4, 0.7)
    )


def primary(batch):
    return next(row for row in batch if row.c == 3 and row.p == 0.25)


def row_at(run, pair, x, month=202407):
    data = Stream(first=0, scan=x)
    event = take(data)
    visit = replace(event.trigger.visit, pair=pair, month=month, run=run)
    event = replace(event, trigger=replace(event.trigger, visit=visit))
    return primary(p.act(data, event, forecast()))


class Decision(unittest.TestCase):
    def test_receipt(self):
        data = Stream(scan=10.0, first=10.0)
        s = take(data)
        model = forecast()
        flags = []

        def seen(a, z, wanted):
            self.assertEqual(len(flags), 9)
            return inputs.buy(a, z, wanted)

        prepare = p.propose

        def ask(*args):
            q = prepare(*args)
            flags.append(q.paid)
            return q

        with patch.object(p, "propose", ask), patch.object(p, "buy", seen):
            views = p.act(data, s, model)
        self.assertEqual(
            {(b.c, b.p) for b in views},
            {(c, k) for c in (1, 3, 5) for k in (0.0, 0.25, 0.5)},
        )
        self.assertEqual(data.hits.count((1, 2)), 1)
        result = primary(views)
        self.assertEqual(
            result.paid, sum(1 << j for j in (9, 10, 11, 12, 14, 18, 19, 20))
        )
        self.assertEqual(result.indication.value, 0.0)
        # M predicts 3.5. F evaluated at a raw zero predicts 2.9.
        expected = [0, 1, 1, 1, 1, 1, 1, 1, 1, 0, 0, 0, 0, 1, 0, 1, 0, 0, 0, 0]
        self.assertEqual([int(d.verify) for d in result.choices[:20]], expected)
        self.assertAlmostEqual(result.choices[12].forecast.risk, 2.9)
        self.assertTrue(result.choices[12].carry and result.choices[12].check)
        for c in (1, 3, 5):
            counts = [a.paid for a in views if a.c == c]
            self.assertEqual(counts[0] & counts[1], counts[1])
            self.assertEqual(counts[2] & counts[1], counts[2])

    def test_paid_branch_only(self):
        cases = [row_at(1, 1, x) for x in [-12.0, 0.0, 12.0, None]]
        for k in cases:
            self.assertEqual(k.paid, cases[0].paid)
            for j in range(21):
                if not k.paid & (1 << j):
                    self.assertEqual(k.choices[j], cases[0].choices[j])
        failed = cases[-1]
        for j in [9, 10, 11, 12, 14, 18, 19, 20]:
            self.assertEqual(failed.choices[j], failed.choices[8])
        self.assertTrue(failed.choices[15].verify)
        self.assertFalse(failed.choices[16].verify)
        self.assertFalse(failed.choices[17].verify)
        self.assertTrue(failed.choices[18].verify)
        self.assertTrue(failed.indication.charged)
        self.assertIsNone(failed.indication.value)

    def test_strict_boundaries(self):
        for c in (1, 3, 5):
            self.assertFalse(p.threshold(learning.Forecast(c, -c), c).verify)
        z = Stream(first=0.0, scan=3.0)
        actions = p.act(z, take(z), forecast())
        key = primary(actions)
        self.assertFalse(key.choices[9].verify)
        self.assertTrue(key.choices[10].verify)
        self.assertTrue(all(not r.paid & (1 << 13) for r in actions if r.c == 1))
        self.assertTrue(all(not r.paid & (1 << 14) for r in actions if r.c == 1))
        self.assertTrue(all(r.paid & (1 << 14) for r in actions if r.c == 5))
        self.assertTrue(
            all(not r.paid & (1 << 13) for r in actions if r.c == 3 and r.p >= 0.25)
        )

    def test_ratio(self):
        stream = Stream(first=100.0, scan=101.0002)
        row = primary(p.act(stream, take(stream), forecast()))
        f = forecast().measures.after(
            row.session.history, row.indication.value / 1.0001
        )
        self.assertEqual(row.choices[19].forecast, f)
        self.assertNotEqual(row.choices[19].forecast, row.choices[14].forecast)

    def test_ineligible(self):
        for data in [Stream(delivery=1800), Stream(laser=None), Stream(first=None)]:
            s = take(data)
            row = primary(p.act(data, s, forecast()))
            self.assertEqual(row.paid, 0)
            self.assertNotIn((1, 2), data.hits)
            self.assertFalse(row.indication.charged)
            bits = [x.verify for x in row.choices]
            if s.history.forced:
                self.assertEqual(bits, [True] * 21)
            else:
                self.assertEqual(bits[9:], [bits[8]] * 12)

    def test_knots(self):
        class Clip:
            def knots(self, j):
                return (-4.0, 4.0) if j in (-2, 29) else (-1.6, 3.2)

        def after(h, x):
            def C(a):
                return min(4.0, max(-4.0, a))

            return learning.Forecast(3.0 - C(x) + 0.9 * C((abs(x) - 0.8) / 0.6), 0.0)

        m = SimpleNamespace(fresh=Clip(), after=after)
        for t in (2.0, 4.0, 6.0):
            self.assertLess(after(history(), t).risk, 3.0)
        self.assertGreater(after(history(), 3.2).risk, 3.0)
        d = p.informed(m, history(), 4.0, 3)
        self.assertFalse(d.verify)
        self.assertTrue(d.carry and d.check)

    def test_cancelled_slopes_are_unresolved(self):
        rows = [
            example(1, x, y)
            for x, y in zip([-4.0, -1.0, 1.0, 4.0], [4.0, 1.0, 0.0, 0.0], strict=True)
        ]
        m = learning.fit(rows).measures
        q = p.informed(m, history(), 2.0, 1)
        self.assertTrue(q.carry and q.check)
        self.assertTrue(q.uncertain)

    def test_shared_numeric_tie_does_not_change_nominal_actions(self):
        fit = learning.fit(
            [
                example(1, -3.0, 13.5),
                example(2, -1.0, 4.5),
                example(2, 1.0, 0.0),
                example(1, 3.0, 0.0),
            ]
            * 2
        )
        for t in (2.0, 3.35):
            data = Stream(first=0.0, scan=t)
            row = primary(p.act(data, take(data), fit))
            for k in (12, 13, 14):
                choice = row.choices[k]
                self.assertTrue(row.bought(k))
                self.assertTrue(choice.carry and choice.check)
                self.assertEqual(choice.verify, choice.forecast.risk > 3.0)
                self.assertEqual(choice, row.choices[12])

    def test_cheaper_constant(self):
        a, b = example(1, 0.0, 3.0), example(1, 0.0, math.nextafter(3.0, math.inf))
        trained = learning.fit([a, b])
        self.assertTrue(p.propose(trained, history(), 1, 0.25).initial[2].verify)
        trained = learning.fit([a, a])
        self.assertFalse(p.propose(trained, history(), 1, 0.25).initial[2].verify)

    def test_bounds_on_grid(self):
        rows = [example(j + 1, float(j - 4), float((j - 4) ** 2)) for j in range(10)]
        m = learning.fit(rows).measures
        for x in (-12.0, -2.0, -0.75, 0.0, 1.05, 2.0, 12.0):
            levels = [m.after(history(), x + t / 50).risk for t in range(-100, 101)]
            for c in (1, 3, 5, 8, 11, 20):
                d = p.informed(m, history(), x, c)
                self.assertEqual(
                    (d.carry, d.check), (min(levels) <= c, max(levels) > c)
                )


class Rotations(unittest.TestCase):
    def test_last_donor(self):
        a, b = row_at(1, 7, 0.0), row_at(2, 8, 4.0)
        aa, bb = p.rotate([a, b], forecast().measures)
        self.assertEqual(aa.donor_run, 2)
        self.assertTrue(aa.choices[20].verify)
        self.assertFalse(aa.alternate.verify)
        self.assertFalse(bb.choices[20].verify)
        self.assertTrue(bb.alternate.verify)
        (solo,) = p.rotate([a], forecast().measures)
        # The alternative uses the same value and decision. The perturbation
        # analysis applies to 14 only, and the original choice could flip.
        self.assertEqual(solo.choose(20).forecast, a.choices[14].forecast)
        self.assertEqual(solo.choose(20).verify, a.choices[14].verify)
        with self.assertRaises(ValueError):
            a.choose(20)
        self.assertEqual(aa.choose(20, 2), aa.alternate)
        self.assertEqual(aa.choose(14, 2), aa.choices[14])
        self.assertNotEqual(aa.choose(20, 2), aa.choose(20))

    def test_after_deletion(self):
        rows = [
            row_at(1, 1, 3.0),
            row_at(1, 2, 0.0),
            row_at(2, 3, None),
            row_at(3, 4, 0.0),
            row_at(3, 5, 2.0),
            row_at(4, 6, 0.0),
            row_at(5, 7, 1.0, 202408),
            row_at(6, 8, -2.0, 202408),
        ]
        model = forecast().measures
        all_rows = p.rotate(rows, model)
        self.assertEqual([a.donor_run for a in all_rows], [1, 3, 0, 3, 4, 1, 6, 5])
        self.assertEqual(
            all_rows, list(reversed(p.rotate(list(reversed(rows)), model)))
        )
        for drop in range(1, 7):
            remain = [r for r in rows if r.session.trigger.visit.run != drop]
            recalculated = p.rotate(remain, model)
            observed = [
                r.alternate if r.donor_run == drop else r.choices[20]
                for r in all_rows
                if r.session.trigger.visit.run != drop
            ]
            self.assertEqual(observed, [r.choices[20] for r in recalculated])
        with self.assertRaises(ValueError):
            p.rotate([rows[0], rows[0]], model)
