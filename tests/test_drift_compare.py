"""Compare every branch of small paid experiments with fixed action costs."""

import unittest
from dataclasses import replace
from fractions import Fraction
from itertools import product

from scripts.drift import compare, ledger, policy
from tests.test_drift_ledger import four, job, tied


class Comparisons(unittest.TestCase):
    def test_free_gate(self):
        q = ledger.compute(four(), False)
        panel = compare.analyze(q)
        self.assertEqual(panel.rate, 0.5)
        self.assertEqual(panel.additional, -0.125)
        self.assertEqual(panel.best_free, -0.0625)
        self.assertEqual(panel.neither, 0.625)
        self.assertEqual(panel.best_selector, 0.9375)
        self.assertEqual(panel.best_perfect, 0.9375)
        self.assertEqual(panel.value_selector, 0.0)
        self.assertEqual(panel.value_perfect, 0.0)
        self.assertEqual(panel.value_valid, 0.0)
        self.assertEqual(panel.benefit, 1.0)
        self.assertEqual(panel.paid, 0.125)
        self.assertEqual(panel.avoided, 0.125)
        self.assertEqual(panel.forgone, 0.0)
        self.assertEqual(panel.purchases, 1)
        self.assertEqual(panel.actions, 1)
        self.assertEqual((panel.versus[8].mean, panel.versus[12].mean), (0.875, 0.125))
        self.assertEqual(
            (panel.versus[15].mean, panel.versus[16].mean), (-0.0625, 0.875)
        )
        self.assertEqual(panel.versus[18].mean, 0.0625)
        self.assertEqual(panel.versus[8].every_fee, 0.875)
        self.assertEqual(panel.versus[0].every_fee, 0.625)
        m = panel.versus[8]
        self.assertEqual((m.to_verify, m.to_carry), (1, 0))
        self.assertEqual((m.gain, m.harm, m.tie), (1, 1, 2))
        self.assertEqual((m.helpful, m.hurtful, m.neutral), (1, 0, 3))
        self.assertEqual((m.by_verify, m.by_carry, m.fee), (1.0, 0.0, -0.125))
        self.assertEqual((m.input_low, m.input_high), (-0.1875, 0.875))
        self.assertEqual((m.hidden_low, m.hidden_high), (0.625, 1.125))
        self.assertEqual(
            (panel.versus[12].input_low, panel.versus[12].input_high), (0.125, 0.125)
        )
        self.assertEqual(
            (panel.versus[16].mean, panel.versus[15].by_carry), (0.875, 0.0625)
        )
        self.assertIsNone(panel.versus[20].input_low)

    def test_ceiling(self):
        q = ledger.compute(
            [
                job(1, 8.0, want=True, observed=False),
                job(2, 0.25, base_verify=True),
                job(3, 10.0, eligible=False),
                job(4, 1.0, want=True, all_buy=True),
            ],
            False,
        )
        a = compare.analyze(q)
        self.assertEqual(a.best_selector, 0.625)
        self.assertEqual(a.best_perfect, 1.8125)
        self.assertEqual(a.best_valid, 0.625)
        self.assertEqual(a.benefit, -0.5)
        self.assertEqual(a.avoided, 0.0625)
        self.assertEqual(a.forgone, 0.6875)
        self.assertEqual(a.versus[12].mean, -0.625)
        self.assertEqual(
            a.value_selector - a.best_selector,
            q.methods[q.free[0]].mean - q.methods[8].mean,
        )
        self.assertEqual(a.versus[12].by_verify, -0.6875)
        self.assertEqual(a.versus[12].by_carry, 0.0)
        self.assertEqual(a.versus[8].mean, -0.625)

    def test_unavailable(self):
        for rows in (
            [],
            [job(1, None, missing=True)],
            [job(1, None, forced=True)],
            [job(1, 0.0, eligible=False)],
        ):
            q = ledger.compute(rows, True)
            a = compare.analyze(q)
            self.assertIsNone(a.additional)
            self.assertIsNone(a.purchases)
            self.assertIsNone(a.actions)
            if not q.n:
                self.assertIsNone(a.best_free)
                self.assertIsNone(a.best_selector)
                self.assertIsNone(a.versus[12].mean)
            else:
                self.assertEqual(a.best_perfect, 0.0)
                self.assertEqual(a.versus[12].mean, 0.0)
            if not q.defined:
                self.assertIsNone(a.versus[8].hidden_low)

    def test_exact_fee_tie(self):
        for rule in (False, True):
            panel = compare.analyze(ledger.compute(tied(), rule))
            m = panel.versus[8]
            self.assertEqual(m.mean, 0)
            self.assertEqual(m.gain, 1)
            self.assertEqual(m.harm, 1)
            self.assertEqual(
                (m.by_verify, m.by_carry, m.fee),
                (Fraction(1, 24 if rule else 18), 0, -Fraction(1, 24 if rule else 18)),
            )
            self.assertEqual(panel.actions, 1)
            self.assertEqual(panel.purchases, 1)
            self.assertEqual(panel.rate, Fraction(1, 6) if rule else Fraction(2, 9))

    def test_exact_extremes(self):
        # The first case can pass through y=0. The third lacks a projected
        # scale. Compare fixed decisions on the covered rows from scratch.
        rows = [
            job(1, -0.25, run=1, want=True, all_buy=True, sd=2.0, flip=True),
            job(2, 9.0, run=1, want=True, all_buy=False, base_verify=True, flip=True),
            job(
                3,
                3.0,
                run=1,
                want=True,
                all_buy=False,
                base_verify=True,
                sd=None,
                flip=True,
            ),
            job(4, 8.0, run=2, want=False, all_buy=True, flip=True),
        ]
        for rule in (False, True):
            report = compare.analyze(ledger.compute(rows, rule))
            self.assertEqual(report.known, 3)
            self.assertEqual(report.versus[8].missing_changes, 1)
            for k in (*policy.FREE, 12):
                m = report.versus[k]

                def charged(r, j, d, toggle=False):
                    f = r.choices[j]
                    check = f.verify
                    if toggle and f.carry and f.check:
                        check = not check
                    return (3 if check else Fraction(d)) + Fraction(
                        int(r.action.bought(j)), 4
                    )

                def averaged(block, ds, choices, k=k, rule=rule):
                    net = [
                        charged(r, k, d, t) - charged(r, 14, d, t)
                        for r, d, t in zip(block, ds, choices, strict=True)
                    ]
                    if rule:
                        return (sum(net[:-1]) / (len(net) - 1) + net[-1]) / 2
                    return sum(net) / len(net)

                ns = [
                    averaged(rows, (0.25, 9.0, 3.0, 8.0), t)
                    for t in product((False, True), repeat=4)
                ]
                self.assertEqual((m.input_low, m.input_high), (min(ns), max(ns)))
                piece = rows[:2] + rows[3:]
                hs = [
                    averaged(piece, d, (False,) * 3)
                    for d in product((0.0, 2.25), (8.0, 10.0), (7.0, 9.0))
                ]
                self.assertEqual((m.hidden_low, m.hidden_high), (min(hs), max(hs)))
                self.assertEqual(
                    m.covered, averaged(piece, (0.25, 9.0, 8.0), (False,) * 3)
                )

    def test_invalid_quit(self):
        row = job(1, 4.0, want=True, all_buy=True)
        choices = list(row.choices)
        choices[14] = policy.fixed(False)
        with self.assertRaisesRegex(ValueError, "purchase"):
            compare.analyze(
                ledger.compute([replace(row, choices=tuple(choices))], False)
            )
