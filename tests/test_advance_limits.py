"""Small independent checks on the two different lower bounds."""

import unittest

import numpy as np

from scripts.advance.limits import Regret, attained, forced, obstruction


class LimitTest(unittest.TestCase):
    def test_unsigned_prices(self):
        r = np.array([[4, 2]], np.uint8)
        h = np.array([[6, 1]], np.uint8)
        total, code = attained(r, h, np.array([[0, 1]]))
        self.assertEqual((total[0], code[0]), (1, 1))
        game = Regret(r, h, np.array([1], np.uint64))
        self.assertEqual(game.merge([0]), 0)
        with self.assertRaises(ValueError):
            Regret(r, h, np.array([2**64 - 1], np.uint64))
        with self.assertRaises(ValueError):
            attained(r, np.array([[2**64 - 1, 2]], np.uint64), np.array([[0, 1]]))

    def test_merge_and_budget(self):
        # Three profiles. A single move earns three now at the expense
        # of one additional unknown price, or none with no charge.
        r = np.array([[3, 0, -1], [3, 0, 1]])
        h = np.array([[0, 0, 0], [4, 0, 4], [2, 0, 2]])
        mult = np.array([2, 4, 1])
        q = Regret(r, h, mult)
        self.assertEqual(q.merge([0, 1]), 8)
        self.assertEqual(q.merge([0, 2]), 0)
        self.assertEqual(q.merge([0, 1, 2]), 8)
        self.assertEqual(q.merge([1, 2]), 2)
        self.assertEqual(q.merge([1]), 0)
        self.assertEqual(forced(q, [0, 1], 2), [[0, 2], [1]])
        with self.assertRaises(ValueError):
            forced(q, [0, 1], 9)
        with self.assertRaises(ValueError):
            forced(q, [0, 0], 1)
        with self.assertRaises(ValueError):
            Regret(r, h, np.array([1, 1, 0]))

    def test_price_asymmetry_requires_all_true_optima(self):
        # Charges (00,10,01). At prices (2,0) A0 prefers 00, A1 prefers
        # 01, A2 ties between 00 and 01. Price one on both selects the
        # larger current result on A0 by secondary priority here.
        charges = np.array([[0, 0], [1, 0], [0, 1]])
        r = np.array([[7, 8, -1], [3, -1, 4], [4, -1, 4]])
        rank = np.array([[1, 0, 2], [1, 2, 0], [0, 2, 1]])
        low, high = obstruction(r, rank, charges, np.array([2, 0]), 0, 1)
        self.assertEqual(low.tolist(), [True, False, False])
        self.assertEqual(high.tolist(), [False, True, False])
        rank[0] = [0, 1, 2]
        low, high = obstruction(r, rank, charges, np.array([2, 0]), 0, 1)
        self.assertFalse(low.any())

    def test_arbitrary_goal_weight_and_shift(self):
        # One price is sent per B, even when the jobs disagree.
        r = np.array([[4, 0], [0, 4]])
        d = np.array([[4, 0], [0, 4], [3, 3]])
        plans = np.array([[0, 1], [0, 1]])
        score, code = attained(r, d, plans)
        self.assertEqual(score.tolist(), [4, 4, -2])
        self.assertEqual(code.tolist(), [1, 0, 0])
        with self.assertRaises(ValueError):
            attained(r, d, np.array([[-1, 1], [0, 1]]))
