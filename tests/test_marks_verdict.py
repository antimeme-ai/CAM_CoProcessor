"""A paired comparison must respect its unit, population and tie rule."""

import unittest

import numpy as np
from numpy.testing import assert_array_equal as same

from scripts.marks import verdict as v
from scripts.marks.train import SEEDS


class Comparison(unittest.TestCase):
    def test_strict_wins(self):
        delta = np.array([[2, 1, -1], [1, 1, -1], [4, 1, -1], [2, 1, -1], [0, 0, 0]])
        # Four favorable starts, two of three groups and one tied start.
        self.assertEqual(v.wins(delta), (9, 4, 1, 0, 2, 0, 1, 1))
        self.assertEqual(v.wins(-delta), (-9, 0, 1, 4, 1, 0, 2, 0))
        no = delta.copy()
        no[0, 1] = -3
        self.assertEqual(v.wins(no)[4:], (1, 1, 1, 0))
        with self.assertRaises(ValueError):
            v.wins(delta[:4])

    def test_nonpositive_or_negative_gain(self):
        self.assertEqual(v.gap(50, 5, 8, 12), (10, 20, 1))
        self.assertEqual(v.gap(49, 5, 8, 12), (9, 20, 0))
        self.assertEqual(v.gap(15, 1, 16, 16), (-1, 0, -1))
        self.assertEqual(v.gap(13, 1, 16, 14), (-3, -2, -1))

    @staticmethod
    def results():
        records = []
        methods = [11, 17, 18, 19, *[100 * i + j for i in [1, 2] for j in SEEDS]]
        for w in [0, 1]:
            for method in methods:
                rows = []
                for g, n in enumerate([8, 1, 2]):
                    mass = n if not w else 8
                    grade = 100
                    if method == 17:
                        grade = 130
                    if method == 19:
                        grade = 150
                    if method == 18:
                        grade = [105, 90, 90][g] if w == 0 else [99, 104, 101][g]
                    if method // 100 == 1:
                        grade = [102, 98, 97][g]
                    rows.append(
                        [
                            n,
                            mass,
                            grade * mass,
                            70 * mass,
                            70 * mass,
                            0,
                            100 * mass,
                            0,
                            0,
                            (grade - 70) * mass,
                            (grade - 70) * mass,
                            0,
                            200 * mass,
                            0,
                            0,
                            0,
                            0,
                        ]
                    )
                    records.append([w, method, g, *rows[-1]])
                records.append([w, method, -1, *np.sum(rows, axis=0)])
        r = np.array(records)
        return r[np.random.default_rng(16).permutation(len(r))]

    def test_fixed_price_and_piece_limits(self):
        r = self.results()
        fixed = r[r[:, 1] == 11].copy()
        fixed[:, 1] = 1
        weaker = fixed.copy()
        weaker[:, 1] = 15
        for column in (5, 6, 7):
            weaker[:, column] -= weaker[:, 4]
        with self.assertRaises(ValueError):
            v.reconcile(np.vstack([r, fixed, weaker]), [1, 11, 15, 17, 18, 19], 2)
        for col, value in [
            (7, 1),
            (13, 5000),
            (18, 100),
            (19, 4609),
            (11, 101),
            (15, 9217),
        ]:
            data = r.copy()
            data[:, col] = value * data[:, 4]
            with self.assertRaises(ValueError):
                v.reconcile(data, [11, 17, 18, 19], 2)

    def test_failure_roster(self):
        from tests.test_marks_selection import Selection

        ex = Selection()
        ex.setUp()
        f, m, b = ex.f, ex.m, ex.b
        bad = np.zeros((65, 4), int)
        bad[:, 0] = np.sort(100 * m[:, 0] + m[:, 2])
        same(v.failures(f, m, b, bad), [0, 0, 0, 0])
        with self.assertRaises(ValueError):
            v.failures(np.zeros_like(f), m, b, bad)
        bad[1, 2] = 2
        with self.assertRaises(ValueError):
            v.failures(f, m, b, bad)
        bad[1, 2] = 1
        same(v.failures(f, m, b, bad), [0, 0, 1, 0])
        bad[1, 1] = 1
        with self.assertRaises(ValueError):
            v.failures(f, m, b, bad)

    def test_infeasible_claims(self):
        for method, population in [
            (111, [[200] * 3, [200] * 3]),  # Above exact at both weights.
            (111, [[132] * 3, [132] * 3]),  # Above the best price but below exact.
            (
                18,
                [[99, 104, 101], [105, 90, 90]],
            ),  # Inferior to other blind assignment.
        ]:
            r = self.results()
            for w, values in enumerate(population):
                use = (r[:, 0] == w) & (r[:, 1] == method)
                for g, val in enumerate(values):
                    k = use & (r[:, 2] == g)
                    r[k, 5] = r[k, 4] * val
                    r[k, 12] = r[k, 5] - r[k, 6]
                    r[k, 13] = r[k, 12]
                r[use & (r[:, 2] == -1), 3:] = r[use & (r[:, 2] >= 0), 3:].sum(axis=0)
            with self.assertRaises(ValueError):
                v.reconcile(r, [11, 17, 18, 19], 2)

    def test_two_weightings(self):
        report, pairs, details = v.reconcile(self.results(), [11, 17, 18, 19], 2)
        a = np.array(report)
        same(
            a[(a[:, 0] == 0) & (a[:, 1] == 100), :10],
            [[0, 100, 5, 11, 11, 5540, 5550, 7150, -10, 1600]],
        )
        # Blind has newly selected plans, so the comparator changes.
        same(
            a[(a[:, 0] == 1) & (a[:, 1] == 100), :10],
            [[1, 100, 5, 11, 24, 11880, 12160, 15600, -280, 3440]],
        )
        same(
            pairs,
            [[0, 200, 40, 5, 0, 0, 1, 0, 2, 0], [1, 200, -120, 0, 0, 5, 1, 0, 2, 0]],
        )
        self.assertEqual(len(details), 2 * 5 * 3)
        for what in [0, 1, 2]:
            r = self.results()
            if what == 0:
                r[1] = r[0]
            if what == 1:
                r[r[:, 1] == 111, 1] = 200
            if what == 2:
                # A plausible, self-consistent set of changed results for one fixed method.
                use = (r[:, 1] == 111) & (r[:, 0] == 0) & (r[:, 2] <= 0)
                r[use, 5] += 1
                r[use, 6] += 1
            with self.assertRaises(ValueError):
                v.reconcile(r, [11, 17, 18, 19], 2)
