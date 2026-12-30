"""Compare against literal maxima and observed member totals, never a learned fit."""

import os
import unittest
from pathlib import Path
from tempfile import TemporaryDirectory

import numpy as np
from numpy.testing import assert_array_equal as same

from scripts.advance.data import Bank, Fold, Goals
from scripts.marks.grids import make
from scripts.marks.observer import solve
from scripts.marks.records import measured
from scripts.marks.score import Accounts, choices, decomposition, mass, restrict
from scripts.marks.value import ACTIVE, codes, matrix_scores


class Synthetic(unittest.TestCase):
    def test_refit_by_panel_weights_before_restriction(self):
        groups = np.array([9, 9, 9, 8])
        j = np.zeros((4, 7), np.int64)
        j[:3, 0] = 1
        j[-1, 1] = 2
        k = np.zeros((4, 1), np.int16)
        pooled = mass(groups, False)
        balanced = mass(groups, True)
        same(pooled, [1] * 4)
        same(balanced, [1, 1, 1, 3])
        # Every B has a different optimal code from one other member of the key.
        for w, c in [(pooled, 0), (balanced, 1)]:
            fixed, shared, each = choices(j, k, w)
            same(fixed, [c] * 4)
            same(shared, fixed)
            same(each, [0, 0, 0, 1])
        k[0] = 1
        fixed, shared, each = choices(j, k, balanced)
        same(shared, [0, 1, 1, 1])
        # An exact tie under pooled mass uses the smallest code.
        same(choices(j, k, pooled)[1], [0, 0, 0, 0])
        with self.assertRaises(ValueError):
            choices(j, k, np.zeros(4, int))

    def test_signed_sum_and_projection_costs(self):
        # The menu price improves on the full one in the shifted A population.
        j = np.array([[8, 6, 9, 7, 5, 4, 0], [1, 2, 1, 2, 3, 7, 8]])
        f = np.array([[3, 4, 2, 1, 0, 0, 0], [1, 0, 2, 1, 1, 1, 0]])
        d = np.array([[6, 0, 2, 1, 0, 0, 0], [1, 0, 2, 1, 1, 1, 0]])
        sent = np.array([2, 6])
        z = decomposition(j, f, d, sent)
        same(z, [[3, -2, -1, 2, 4], [7, 0, -6, 1, 1]])
        same(z[:, :3].sum(1), [0, 1])
        with self.assertRaises(ValueError):
            decomposition(j, f, d, np.array([3, 5]))


@unittest.skipUnless(os.environ.get("CAM_ADVANCE"), "requires earlier A bank")
class PriorWork(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.b = make().take(slice(0, 5))
        root = Path(os.environ["CAM_ADVANCE"])
        cls.a = Bank(root, Goals(root), Fold.COMPARE)
        temp = TemporaryDirectory()
        cls.addClassCleanup(temp.cleanup)
        cls.root = Path(temp.name)
        solve(cls.b.ids, cls.b.grid, cls.root / "compare", threads=2)
        cls.bank = measured(cls.root, cls.b.ids)
        cls.accounts = Accounts(cls.a, cls.bank)

    def test_recover_hand_values_and_costs(self):
        panel = restrict(self.accounts, self.b)
        same(
            panel.j[2:4],
            [
                [5076, 5015, 4906, 2378, 3386, 5076, 4913],
                [5363, 5276, 5450, 4273, 4595, 5402, 5365],
            ],
        )
        same(panel.full, self.bank.d)
        same(codes(matrix_scores(panel.full)), [6, 6, 0, 2, 0])
        self.assertEqual(panel.j[2:4].max(1).sum(), 10526)
        self.assertEqual(panel.j[2:4].sum(0).max(), 10478)
        self.assertEqual(panel.exact[2:4].sum(), 10574)
        # Reordering should only reorder the physical totals.
        ix = np.array([3, 1, 2])
        sub = restrict(self.accounts, self.b.take(ix))
        same(sub.j, panel.j[ix])
        same(sub.exact, panel.exact[ix])
        with self.assertRaises(ValueError):
            restrict(self.accounts, self.b.take([1, 1, 2]))

    def test_weighted_blind_and_separate(self):
        panel = restrict(self.accounts, self.b)
        p = panel.pairs
        r = p.first.menu.r
        for w in [np.ones(5, dtype=int), np.array([6, 1, 2, 4, 9])]:
            result = panel.bounds(w)
            blind = p.value(result.blind, p.b)
            exact = p.value(result.exact, p.b)
            same(exact, p.exact)
            check = []
            for row in r:
                check.append(
                    max(
                        (int(row[i]) + p.second.k - p.second.h[:, i]) @ w
                        for i in np.flatnonzero(row >= 0)
                    )
                )
            same(blind @ w, check)
            ij = np.arange(len(w))
            for method in (15, 16, 17):
                values = result.code(method)
                got = panel.j[ij, np.searchsorted(ACTIVE, values)]
                if method == 15:
                    self.assertEqual(got @ w, (w @ panel.j).max())
                if method == 17:
                    same(got, panel.j.max(1))
                self.assertLessEqual(got @ w, panel.exact @ w)

    def test_report_for_fixed_and_reselected_prices(self):
        from scripts.marks.score import report

        panel = restrict(self.accounts, self.b)
        labels = np.array([1, 11, 13, 111])
        price = codes(matrix_scores(panel.full))
        sent = np.stack([np.zeros(5, int), price, price, price[::-1]])
        with TemporaryDirectory() as td:
            out = Path(td) / "test"
            report(panel, labels, sent, panel.full, out)

            def rows(name):
                return np.genfromtxt(
                    out / f"{name}.tsv", names=True, dtype=None, encoding="ascii"
                )

            scores = rows("scores")
            k = scores[(scores["weight"] == 0) & (scores["group"] == -1)]
            self.assertEqual(len(k), len(labels) + 8)
            same(k["total"], k["A"] + k["B"])
            best = int(panel.j.max(1).sum())
            full = int(panel.exact.sum())
            actual = {row["method"]: row["total"] for row in k}
            self.assertEqual(actual[19], full)
            self.assertEqual(actual[17], best)
            self.assertEqual(actual[15], panel.j.sum(0).max())
            self.assertEqual(actual[1], panel.j[:, 0].sum())
            self.assertEqual(actual[13], actual[11])
            d = rows("loss")
            k = d[(d["weight"] == 0) & (d["group"] == -1)]
            for r in k:
                self.assertEqual(
                    best - actual[r["method"]], r["shift"] + r["menu"] + r["prediction"]
                )
            self.assertFalse(d["menu"].any())
            self.assertTrue((d["fit_full"] >= 0).all())
            self.assertTrue((d["fit_small"] >= 0).all())
            for name in ("moves", "strata", "loss", "jobs", "values"):
                self.assertGreater(len(rows(name)), 1)
            with self.assertRaises(FileExistsError):
                report(panel, labels, sent, panel.full, out)
        with TemporaryDirectory() as td:
            out = Path(td) / "bad"
            bad = sent.copy()
            bad[2, 0] = 1
            with self.assertRaises(ValueError):
                report(panel, labels, bad, panel.full, out)

    def test_price_beyond_available_information(self):
        from dataclasses import replace

        from scripts.marks.score import report

        panel = restrict(self.accounts, self.b)
        k = panel.inputs.copy()
        k[3] = k[2]
        price = codes(matrix_scores(panel.full))
        with TemporaryDirectory() as td:
            out = Path(td) / "test"
            with self.assertRaisesRegex(ValueError, "equal menu"):
                report(
                    replace(panel, inputs=k),
                    np.array([11, 13]),
                    np.stack([price, price]),
                    panel.full,
                    out,
                )

    def test_diagnostic_row_alias(self):
        panel = restrict(self.accounts, self.b)
        witness = panel.pairs.first.control(3)
        delta = panel.delta(witness)
        self.assertEqual(delta[0, 0, 1], 0)
        carry = panel.pairs.first.control(1)
        self.assertEqual(panel.delta(carry)[0, 3, 1], 74)

    def test_hand_bound_has_no_positive_gap(self):
        panel = restrict(self.accounts, self.b)
        for balanced, a, b in [(False, 26079, 26083), (True, 62635, 62682)]:
            w = mass(self.b.group, balanced)
            blind = panel.bounds(w).blind
            self.assertEqual(panel.j.max(1) @ w, a)
            self.assertEqual(panel.pairs.value(blind, panel.pairs.b).sum(0) @ w, b)

    def test_identical_current_plan_is_an_invariant(self):
        panel = restrict(self.accounts, self.b)
        selected = codes(matrix_scores(panel.full))
        delta = panel.delta(panel.assign(selected))
        for col in range(7):
            change = delta[:, col]
            same(
                change[:, 2] - change[:, 3] + change[:, 4] - change[:, 5],
                panel.j[:, col]
                - panel.j[np.arange(5), np.searchsorted(ACTIVE, selected)],
            )
        same(
            delta[np.arange(5), np.searchsorted(ACTIVE, selected)],
            np.zeros((5, delta.shape[-1])),
        )
        with self.assertRaises(ValueError):
            panel.assign(np.full(5, 3))
