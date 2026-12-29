"""Separate parent errors, conditional price estimates and numerical summaries."""

import unittest

import numpy as np

from scripts.advance.diagnostics import errors, group_totals, parent_utility, switches
from scripts.advance.prices import Rows


class DiagnosticTest(unittest.TestCase):
    def test_code_profiles(self):
        actual = np.array(
            [[4, 3], [2, 4], [4, 2], [4, 4], [0, 3], [1, 3], [2, 3], [0, 3]]
        )
        total, best = parent_utility(actual)
        self.assertEqual(total.tolist(), [14, 12])
        self.assertEqual(best.tolist(), [16, 12])
        # Adding an inactive column must not change any ranking.
        inactive = np.full((8, 1), np.iinfo(np.int64).min)
        checked = parent_utility(np.column_stack((inactive, actual)))
        np.testing.assert_array_equal(checked, (total, best))
        self.assertEqual(switches(np.array([1, 1, 1, 0, 0, 1, 1, 0])), (6, 2))
        with self.assertRaises(ValueError):
            switches(np.array([1, 0]))

    def test_unequal_cost_denominator(self):
        y = np.zeros((3, 12), int)
        y[1, 2] = 1
        h = 2 * y.copy()
        h[1, 2] = 3
        h[2, 3] = 2
        f = Rows(np.array([1, 2, 4]), h)
        n, match, mae, mse = errors(y, f, np.array([False, True, True]))
        self.assertEqual((n, match), (2, 0))
        self.assertAlmostEqual(mae, 1 / 24)
        self.assertAlmostEqual(mse, 0.5 / 24)
        n, match, _, _ = errors(y, f, np.ones(3, bool))
        self.assertEqual((n, match), (3, 1))

    def test_novelty_classes(self):
        d = np.array([[1, 2, 3], [4, 5, 6]])
        t = d + np.array([[2, 1, 2], [0, 1, 3]])
        a = np.array([True, False])
        b = np.array([False, True, True])
        self.assertEqual(
            list(group_totals(d, t, a, b)),
            [
                (0, 0, 1, 4, 0, 1),
                (0, 1, 2, 11, 4, 0),
                (1, 0, 1, 1, 2, 0),
                (1, 1, 2, 5, 3, 0),
            ],
        )
        with self.assertRaises(ValueError):
            list(group_totals(t, d, a, b))
