"""Independent paid-work comparisons with and without the west-first reduction."""

import unittest
from functools import lru_cache
from itertools import product

import numpy as np

from scripts.campaign import (
    exact,
    examples,
    general,
    layout,
    plans,
    population,
    probability,
)


class GeneralWork(unittest.TestCase):
    def test_one_known_table_allows_direct_treatment_or_declining_every_opening(self):
        for high, success in [(0.8, 0.5), (0.1, 0.9), (0.6, 0.9)]:
            # Positive homogeneous rows, first west test is sufficient.
            joint = np.outer(
                [1 - high, high / 2, high / 2], [1 - success, success / 2, success / 2]
            )
            for n in range(1, 5):
                v = general.optimum(joint[None], np.ones(1), 13, n)
                self.assertAlmostEqual(
                    v, n * max(0.0, high * (44 + max(0.0, 12 * success - 6.5)) - 18.5)
                )

    def test_allowing_north_first_on_a_later_blank_beats_opening_all_wests(self):
        pair = examples.screen()
        self.assertAlmostEqual(pair[0], 67.157428, places=6)
        self.assertAlmostEqual(pair[1], 67.051968, places=6)
        a, b, serial, returns = examples.constrained()
        self.assertAlmostEqual(a, 48.7776)
        self.assertAlmostEqual(b, 58.2496)
        self.assertEqual(serial, 3)
        self.assertAlmostEqual(returns, 5.4)

    def test_screening_helps_only_after_the_three_west_highs(self):
        first, last = examples.screen_timing()
        np.testing.assert_allclose(
            first, [67.157427905066, 66.759311041846], rtol=0, atol=2e-12
        )
        np.testing.assert_allclose(
            last, [149.192125230424, 149.398101377081], rtol=0, atol=2e-12
        )
        both, restricted = examples.screen()
        self.assertAlmostEqual(
            both - restricted, 0.8**3 * (last[1] - last[0]), places=12
        )

    def test_reduced_tree_matches_either_first_axis_at_both_prices(self):
        for law, fee in product(
            [population.study(i, 2)[j] for i, j in product((0, 1), (0, 1))]
            + [population.task(0, 0, 9)],
            (13, 14),
        ):
            joint = np.empty((8, 3, 3))
            joint[:, 0] = np.array([0.34, 0.33, 0.33]) * 0.2
            joint[:, 1:] = law / 250
            expected = exact.net(exact.oracle(law, fee).value[0], fee)
            self.assertAlmostEqual(
                general.optimum(joint, np.ones(8) / 8, fee, 4), expected, places=10
            )

    def test_conditional_product_and_a_separate_posterior_recursion(self):
        laws = population.study(1, 4)
        weights = np.full((4, 8), 1.0 / 8)
        m = probability.masses(laws / 100, weights)
        singles = probability.one(m)
        pairs = probability.pair(m)
        np.testing.assert_allclose(plans.updates(singles), pairs, atol=1.0e-14)
        np.testing.assert_allclose(
            pairs, pairs.transpose(0, 1, 3, 2, 5, 4), atol=1.0e-14
        )
        issued = plans.solve(singles, 13, plans.quote(pairs, 13))
        for index, law in enumerate(laws / 100):

            @lru_cache(None)
            def value(remaining, posterior, body=law):
                if not remaining:
                    return 0.0
                candidate = [0.0]
                for i in set(remaining):
                    rest = list(remaining)
                    rest.remove(i)
                    worth = 0.0
                    for grade in range(3):
                        masses = np.array(posterior) * body[:, i, grade]
                        p = masses.sum()
                        gain = -6.5 if grade == 0 else 5.5
                        worth += p * (gain + value(tuple(rest), tuple(masses / p)))
                    candidate.append(worth)
                return max(candidate)

            np.testing.assert_allclose(m[index], exact.masses(laws[index]) / 8e8)
            for i, (h, a, b) in enumerate(layout.STATES):
                likelihood = np.ones(8) / 8
                for event in layout.H[h]:
                    likelihood *= law[:, event // 3, event % 3]
                v = value((0,) * a + (1,) * b, tuple(likelihood / likelihood.sum()))
                self.assertAlmostEqual(v, issued.value[index, i], places=11)

    def test_exact_value_of_the_earned_diagnostics(self):
        results = examples.diagnostics()
        np.testing.assert_allclose(
            results[0], [16.751957, -343 / 1840, 23 / 160], atol=5.0e-7
        )
        np.testing.assert_allclose(results[1], [6.11015, 0.1906, -1], atol=1.0e-12)
        np.testing.assert_allclose(
            results[2], [59.861835, 987 / 1600, 2.23375], atol=5.0e-7
        )
        np.testing.assert_allclose(
            results[3], [59.835272, -5943 / 21775, 0.454145], atol=5.0e-7
        )
        np.testing.assert_allclose(results[4], [0.035625, -0.015, 0.419], atol=1.0e-12)
        np.testing.assert_allclose(results[5], [0.035625, 0.015, 0.404], atol=1.0e-12)
        np.testing.assert_allclose(results[6], [0.7, -0.125, 0], atol=1.0e-12)

    def test_zero_and_ineligible_laws_fail_even_at_an_unreachable_state(self):
        p = np.full((8, 3, 3), 1 / 9)
        for q, weight, n in [
            (p[:0], np.zeros(0), 4),
            (p, np.ones(7) / 7, 4),
            (p, np.ones(8), 4),
            (p * np.nan, np.ones(8) / 8, 4),
            (p, np.ones(8) / 8, 0),
        ]:
            with self.assertRaises(ValueError):
                general.optimum(q, weight, 13, n)
        m = probability.masses(np.full((1, 2, 2, 3), 1 / 3), np.ones((1, 2)) / 2)
        for indices in [(0,), (1,), (209,)]:
            bad = m.copy()
            bad[0, indices] = 0
            with self.assertRaises(ValueError):
                probability.pair(bad)
