"""Independent policy prices derived before implementation in Studies 47–51."""

import unittest
from itertools import product
from pathlib import Path

import numpy as np

from scripts.campaign import bridge, exact
from scripts.campaign import layout as g
from scripts.campaign import plans as plan
from scripts.campaign import population as pop


def row(h, a, b):
    return int(g.ROW[g.INDEX[tuple(sorted(h))], a, b])


def forecasts(tables, mass):
    # Enumerate the assignments directly for each ordered pair.
    one = np.zeros((1, 84, 2, 3))
    pair = np.zeros((1, 28, 2, 2, 3, 3))
    for j, h in enumerate(g.H[:84]):
        posterior = np.array(mass, float)
        for i in h:
            posterior *= tables[:, i // 3, i % 3]
        posterior /= posterior.sum()
        one[0, j] = np.einsum("m,mik->ik", posterior, tables)
        if j < 28:
            pair[0, j] = np.einsum("m,mik,mjl->ijkl", posterior, tables, tables)
    return one, pair


class Planning(unittest.TestCase):
    def test_equal_bills_and_equal_profile_forecasts_need_different_pair_actions(self):
        tables = np.array(
            [
                [
                    [1 / 4, 1 / 4 + 3 * t / 16, 1 / 2 - 3 * t / 16],
                    [1 / 2 - 3 * t / 8, 1 / 10, 2 / 5 + 3 * t / 8],
                ]
                for t in [-1, 0, 1]
            ]
        )
        one, pair = forecasts(tables, [1, 2, 1])
        np.testing.assert_allclose(one[0, g.INDEX[(1, 3)]], one[0, g.INDEX[(0, 4)]])
        a, b = row([1, 3], 0, 2), row([0, 4], 0, 2)
        for p in (plan.solve(one, 13), plan.solve(one, 13, plan.quote(pair, 13))):
            self.assertAlmostEqual(p.offers[0, a, 1], -343 / 1840)
            self.assertAlmostEqual(p.offers[0, b, 1], 23 / 160)
            self.assertEqual(p.code[0, a], 0)
            self.assertEqual(p.code[0, b], 3 + 16)
            self.assertEqual(p.code[0, row([], 1, 3)], 2)
            self.assertAlmostEqual(p.value[0, row([], 1, 3)], 3.685430, places=6)
            self.assertAlmostEqual(
                exact.net(p.value[0], 13, (0.5, 0.25, 0.25)), 16.751957, places=6
            )
        np.testing.assert_allclose(plan.updates(one), pair, atol=1e-14)
        q = plan.solve(one, 13, plan.quote(plan.erase(pair), 13))
        self.assertEqual(q.code[0, b], 0)
        self.assertEqual(q.code[0, a], 0)

    def test_order_and_reply_identity_can_change_independently(self):
        tables = (
            np.array([[[100, 99, 1], [2, 99, 99]], [[100, 1, 99], [198, 1, 1]]]) / 200
        )
        other = tables.copy()
        other[:, 0, 1:] = tables[:, 0, :0:-1]
        r = row([], 1, 1)
        for params, chosen, order in [
            (tables, 2 + 8, 0),
            (tables[:, ::-1], 3 + 8, 1),
            (other, 2 + 16, 0),
        ]:
            one, pair = forecasts(params, [0.5, 0.5])
            p = plan.solve(one, 14, plan.quote(pair, 14))
            self.assertAlmostEqual(p.offers[0, r, order], 0.1906)
            self.assertAlmostEqual(p.offers[0, r, 1 - order], -1)
            self.assertEqual(p.code[0, r], chosen)
            self.assertAlmostEqual(
                exact.net(p.value[0], 14, (0.5, 0.25, 0.25), n=2), 6.11015
            )

    def test_fourth_moment_switches_an_earned_action_in_spite_of_three_piece_agreement(
        self,
    ):
        for s, mass, v, total in [
            ([13 / 80, 67 / 80], [1, 1], 987 / 1600, 59.861835),
            ([0.05, 0.5, 0.95], [9, 14, 9], -5943 / 21775, 59.835272),
        ]:
            one, _ = forecasts(np.array([[[1 - r, r / 2, r / 2]] * 2 for r in s]), mass)
            p = plan.solve(one, 13)
            for hi, low in product([1, 2, 4, 5], [0, 3]):
                r = row([hi, low], 1, 1)
                self.assertAlmostEqual(p.offers[0, r, 0], v)
                self.assertEqual(p.code[0, r], 2 + 24 if v > 0 else 0)
                # HH price commits a last question on a third low in both.
                self.assertEqual(p.code[0, row([hi, hi], 0, 2)], 3 + 28)
            self.assertAlmostEqual(
                exact.net(p.value[0], 13, (0.25, 0.375, 0.375)), total, places=6
            )

    def test_erasing_dependence_cannot_erase_a_reply_independent_drift(self):
        one = np.zeros((1, 84, 2, 3))
        one[:] = [1 - 7 / 12, 7 / 24, 7 / 24]
        one[:, 0] = [1 - 6.4 / 12, 6.4 / 24, 6.4 / 24]
        pair = plan.updates(one)
        np.testing.assert_allclose(pair, plan.erase(pair))
        p = plan.solve(one, 13, plan.quote(plan.erase(pair), 13))
        self.assertAlmostEqual(p.value[0, row([], 1, 1)], 0.4)
        self.assertEqual(p.code[0, row([], 1, 1)], 2 + 28)
        simple = plan.solve(one, 13, plan.quote(plan.simultaneous(one), 13))
        self.assertEqual(simple.code[0, row([], 1, 1)], 0)

    def test_answer_prices_include_the_probability_of_reaching_the_continuation(self):
        p = np.zeros((1, 28, 2, 2, 3, 3))
        p[:] = np.array([[0.80, 0.1, 0.01], [0.01, 0.01, 0.02], [0.0, 0.0, 0.05]])
        scores = plan.quote(p, 13)
        self.assertAlmostEqual(scores.first[0, 0, 0, 0], 12 * 0.09 - 6.5)
        np.testing.assert_allclose(
            scores.branch[0, 0, 0, 0],
            [-0.80 * 6.5 + 0.11 * 5.5, -0.01 * 6.5 + 0.03 * 5.5, 0.05 * 5.5],
        )
        p[0, 0, 0, 1] = 0
        with self.assertRaises(ValueError):
            plan.quote(p, 13)
        q = np.full((1, 84, 2, 3), 1 / 3)
        for invalid in [q[:, :83], q * 2, q * np.nan, q[:, 0]]:
            with self.assertRaises(ValueError):
                plan.solve(invalid, 13)

    def test_ties_and_tiny_continuation_contributions(self):
        one = np.full((1, 84, 2, 3), 1 / 3)
        one[:] = [11 / 24, 13 / 48, 13 / 48]
        p = plan.solve(one, 13)
        self.assertFalse(p.code.any())
        terms = plan.quote(plan.updates(one), 13)
        terms.first.fill(0.5)
        terms.branch.fill(0)
        terms.branch[..., 0] = 1e-12
        terms.branch[..., 1] = 2e-11
        p = plan.solve(one, 13, terms)
        self.assertEqual(p.code[0, row([], 1, 1)], 2 + 8)


class IntegerOracle(unittest.TestCase):
    def test_first_balanced_draw_and_all_three_reference_rules(self):
        law = pop.study(0, 1)[0]
        expected = 8310065907 / 3125000000
        z = exact.oracle(law, 13)
        self.assertAlmostEqual(exact.net(z.value[0], 13), 66.8 + expected)
        r = row([], 2, 1)
        self.assertAlmostEqual(z.offers[0, r, 0], 1.63414075)
        self.assertAlmostEqual(z.offers[0, r, 1], 1.160425, places=6)
        self.assertEqual(z.code[0, row([], 1, 1)], 0)
        self.assertEqual(z.code[0, row([], 1, 2)], 3)
        self.assertEqual(z.code[0, r], 2)
        for rule in plan.Look:
            one, pair = forecasts(law / 100, np.ones(8))
            z = exact.oracle(law, 13, rule)
            p = plan.solve(one, 13, mode=rule)
            np.testing.assert_array_equal(z.code, p.code)
            np.testing.assert_allclose(z.value, p.value, atol=1e-12)
            if rule == plan.Look.GREEDY:
                self.assertFalse(z.code[:, g.STATES[:, 0] == 0].any())
            if rule == plan.Look.FULL:
                a = plan.solve(one, 13, plan.quote(pair, 13))
                np.testing.assert_array_equal(a.code, p.code)
                np.testing.assert_allclose(a.value, p.value, atol=1e-12)

    @unittest.skipUnless(
        Path("target/release/cam-campaign").is_file(), "build cam-campaign"
    )
    def test_expected_gain_is_realized_by_the_compiled_policy_in_the_rust_tool(self):
        for law, fee in product(
            [pop.study(i, 1)[0] for i in range(2)] + [pop.task(0, 0, 2)], (13, 14)
        ):
            code = exact.oracle(law, fee)
            x = bridge.score(
                bridge.audit(code.code, fee), pop.weights(law), fee, code.code
            )
            self.assertAlmostEqual(
                x.net.item(), exact.net(code.value[0], fee), places=11
            )
            one, _ = forecasts(law / 100, np.ones(8))
            policies = np.vstack(
                [plan.solve(one, fee, mode=rule).code for rule in plan.Look]
            )
            y = bridge.score(
                bridge.audit(policies, fee), pop.weights(law), fee, policies
            )
            self.assertTrue(np.all(x.net >= y.net))
            q = law.mean(0) / 100
            redraw = plan.solve(np.broadcast_to(q, (1, 84, 2, 3)), fee)
            indep = bridge.score(
                bridge.audit(redraw.code, fee), pop.weights(law, True), fee, redraw.code
            )
            expected = 4 * (0.8 * 44 - 12 - fee / 2) + 1.6 * sum(
                max(0, 12 * (1 - r[0]) - fee / 2) for r in q
            )
            self.assertAlmostEqual(indep.net.item(), expected)


class Tolerance(unittest.TestCase):
    def test_ties_are_relative_to_the_maximum_including_stop(self):
        one = np.full((1, 84, 2, 3), 1 / 3)
        quotes = plan.quote(plan.updates(one), 13)
        quotes.first[:, :, 0, :] = 6.0e-12
        quotes.first[:, :, 1, :] = 1.5e-11
        quotes.branch.fill(0.0)
        gain = np.zeros((1, 84, 2))
        gain[:, 0] = [6.0e-12, 1.5e-11]
        for p in (
            plan.solve(one, 13, quotes),
            plan.weighted(gain, np.full(84, 1.0e-11)),
        ):
            i = row([], 1, 1)
            self.assertEqual(p.code[0, i], 2)
            self.assertEqual(p.value[0, i], 6.0e-12)


class QuoteBoundaries(unittest.TestCase):
    def test_a_retained_price_must_match_the_planning_fee(self):
        one = np.broadcast_to([0.44, 0.28, 0.28], (1, 84, 2, 3))
        old = plan.quote(plan.updates(one), 13)
        self.assertEqual(plan.solve(one, 13, old).code[0, 3], 30)
        self.assertEqual(plan.solve(one, 14).code[0, 3], 0)
        with self.assertRaises(ValueError):
            plan.solve(one, 14, old)

    def test_an_accepted_roundoff_cannot_break_composition(self):
        one = np.broadcast_to([0.4, 0.3, 0.3], (1, 84, 2, 3)) * (1 + 7.0e-11)
        joint = plan.updates(one)
        calculated = plan.quote(joint, 13)
        np.testing.assert_allclose(calculated.first, 0.7, rtol=0, atol=2.0e-15)
        erased = plan.erase(joint * (1 - 7.0e-11))
        plan.quote(erased, 13)
        np.testing.assert_allclose(erased.sum((-1, -2)), 1.0, rtol=0, atol=5.0e-16)
