"""A price for every order and every permitted commitment on the last pair."""

import unittest
from itertools import product
from pathlib import Path

import numpy as np

from scripts.campaign import bridge, exact, issue, offers, plans
from scripts.campaign.issue import View
from scripts.campaign.layout import ACTIVE, LEFT, ROW, STATES, validate_policy


def synthetic(delta=None):
    q = np.tile([0.5, 0.25, 0.25], (1, 84, 2, 1))
    for j, x in enumerate([0.8, 0.1, 0.9]):
        q[0, j + 1, 1] = [x, (1 - x) / 2, (1 - x) / 2]
    if delta is not None:
        x = (5.5 - 2.0e-11) / 12 + delta
        q[0, 4, 0] = [x, (1 - x) / 2, (1 - x) / 2]
    return issue.single(q), q


class Orders(unittest.TestCase):
    def test_valid_menu_equals_registered_choices(self):
        surface = offers.price(*synthetic(), 13, View.COMPLETE)
        self.assertEqual(surface.code.shape, (285,))
        self.assertEqual(surface.proposed.shape, (285, 2))
        np.testing.assert_equal(surface.code, plans.solve(synthetic()[1], 13).code[0])
        self.assertEqual(int(surface.available[ACTIVE].sum()), 164)
        self.assertEqual(int(surface.available[LEFT == 2].sum()), 112)
        for i, (_, a, b) in enumerate(STATES):
            for j, count in enumerate((a, b)):
                self.assertEqual(surface.available[i, j], count > 0)
                if count:
                    code = surface.code.copy()
                    code[i] = surface.proposed[i, j]
                    validate_policy(code)
                    self.assertEqual(code[i] & 3, j + 2)
                    if ACTIVE[i]:
                        self.assertAlmostEqual(
                            surface.amount(i, int(code[i])), surface.total[i, j]
                        )
                else:
                    self.assertEqual(surface.proposed[i, j], 0)
                    self.assertTrue(np.isnan(surface.total[i, j]))
                    self.assertTrue(np.isnan(surface.receipt[i, j]).all())
        for row, code in [
            (-1, 0),
            (285, 0),
            (3, 1),
            (3, 4),
            (3, 10.5),
            (0, 2),
            (3, 255),
            (6, 6),
            (int(np.flatnonzero(~ACTIVE)[0]), 0),
        ]:
            with self.assertRaises((ValueError, TypeError)):
                surface.amount(row, code)

    def test_buying_a_bad_point_for_its_effect_elsewhere(self):
        a, b = synthetic()
        s = offers.price(a, b, 13, View.COMPLETE)
        self.assertEqual(s.code[3], 10)
        np.testing.assert_equal(s.proposed[3], [10, 3])
        np.testing.assert_allclose(s.first[3], [-0.5, -0.5])
        np.testing.assert_allclose(s.total[3], [0.575, -0.5])
        np.testing.assert_allclose(s.branch[3, 0], [-2.05, 1.075, -1.325])
        np.testing.assert_allclose(s.receipt[3, 0], [0.5, 0.25, 0.25])
        np.testing.assert_allclose(s.high[3, 0], [0.2, 0.9, 0.1])
        for order, mask in product(range(2), range(8)):
            cost = -0.5 + sum(
                s.branch[3, order, i] for i in range(3) if (mask >> i) & 1
            )
            self.assertAlmostEqual(s.amount(3, order + 2 + 4 * mask), cost)
        self.assertEqual(s.amount(3, 0), 0)
        self.assertAlmostEqual(s.total[6, 0], 0.575)
        self.assertAlmostEqual(s.total[25, 1], 4.3)
        self.assertTrue(np.isnan(s.branch[6]).all())
        self.assertAlmostEqual(offers.price(a, b, 14, View.COMPLETE).total[3, 0], -0.05)
        self.assertEqual(offers.price(a, b, 14, View.COMPLETE).code[3], 0)
        for view, terms in [
            (View.ERASE, [-1.15, -0.575, -0.575]),
            (View.SIMULTANEOUS, [-0.25, -0.125, -0.125]),
        ]:
            u = offers.price(a, b, 13, view)
            np.testing.assert_allclose(u.branch[3, 0], terms)
            self.assertEqual(u.code[3], 0)

    def test_disagree_on_alternate_even_though_all_winning_bytes_match(self):
        a = offers.price(*synthetic(-1.0e-14), 13, View.COMPLETE)
        b = offers.price(*synthetic(1.0e-14), 13, View.COMPLETE)
        np.testing.assert_equal(a.code, b.code)
        self.assertEqual((a.proposed[3, 1], b.proposed[3, 1]), (7, 3))
        with self.assertRaises(ValueError):
            a.match(b)
        a.match(offers.price(*synthetic(-1.0e-14), 13, View.COMPLETE))

    def test_never_divide_a_signed_value_by_a_clipped_probability(self):
        _, base = synthetic()
        raw = np.zeros((1, 28, 9))
        raw[0, 0, [0, 3]] = [-0.6, 0.1]
        a = issue.Estimate(np.array([True]), signed=raw)
        s = offers.price(a, base, 13, View.SHARED)
        self.assertTrue(s.signed)
        self.assertTrue(np.isnan(s.high[3]).all())
        np.testing.assert_equal(s.receipt[3, 0], [1, 0, 0])
        np.testing.assert_allclose(s.branch[3, 0], [-1.2, 0.6, 0.6])
        self.assertEqual(s.proposed[3, 0], 26)
        self.assertAlmostEqual(s.amount(3, 26), -6.0)
        with self.assertRaises(ValueError):
            offers.price(a, base, 13, View.COMPLETE)


class Classroom(unittest.TestCase):
    def test_exact_constructed_example(self):
        i = ROW[0, 1, 1]
        self.assertEqual(i, 3)
        for fee in (13, 14):
            law = offers.classroom()
            s = offers.known(law, fee)
            oracle = exact.oracle(law, fee)
            np.testing.assert_equal(s.code, oracle.code[0])
            self.assertEqual(s.code[i], 10 if fee == 13 else 0)
            np.testing.assert_allclose(s.high[i, 0], [0.5, 0.8864, 0.1136])
            np.testing.assert_allclose(s.high[i, 1], [0.5] * 3)
            self.assertAlmostEqual(s.total[i, 0], 0.5342 if fee == 13 else -0.0908)
            self.assertAlmostEqual(s.amount(i, 18), -1.7842 if fee == 13 else -2.4092)
            self.assertTrue(
                np.all(s.total[s.available] - oracle.offers[0][s.available] < 1.0e-10)
            )

    @unittest.skipUnless(
        Path("target/release/cam-campaign").is_file(), "build cam-campaign"
    )
    def test_higher_realized_bill_can_reward_a_predictably_bad_edit(self):
        s = offers.known(offers.classroom(), 13)
        opposite = s.code.copy()
        opposite[3] = 18
        policies = np.stack([s.code, opposite, np.zeros_like(opposite)])
        records = bridge.audit(policies, 13)
        paid = bridge.bills(records, 13) / 2
        # Digits west1, west1, west2/north 3, west3/north 2.
        np.testing.assert_equal(paid[:, 3 * 7 + 5], [19.5, 25, 14])
        np.testing.assert_equal(paid[:, 2 * 7 + 5], [25, 19.5, 14])
        np.testing.assert_equal(paid[:, 2 * 7 + 4], [13, 19.5, 14])
        self.assertEqual(s.proposed[3, 0], 10)
