"""Analytic and exhaustive checks of the conventional inspection comparators."""

import math
import unittest
from itertools import combinations
from unittest.mock import patch

import numpy as np
from numpy.testing import assert_allclose, assert_array_equal

from scripts.pockets.baselines import (
    ResidualModel,
    coverage,
    fit,
    improvement,
    uniform_miss,
)


class UniformTests(unittest.TestCase):
    def test_exhaustive_signed_ties_and_forced_openings(self):
        for y in ([-8.], [-6., 6., 1., -2.], [1., -8., -3., 2., 4.]):
            for first in (None, *range(len(y))):
                with self.subTest(pool=y, first=first):
                    largest = max(map(abs, y))
                    expected = []
                    for k in range(1, len(y) + 1):
                        gaps = [largest - max(abs(y[i]) for i in group)
                                for group in combinations(range(len(y)), k)
                                if first is None or first in group]
                        expected.append(sum(gaps) / len(gaps))
                    got = uniform_miss(np.array(y), len(y), forced=first)
                    assert_allclose(got, expected, rtol=2e-15, atol=0)
                    self.assertEqual(got[-1], 0.)

    def test_forced_site_consumes_the_first_purchase(self):
        y = np.array([10., -9., 1.])
        assert_allclose(uniform_miss(y, 2), [10 / 3, 1 / 3])
        assert_allclose(uniform_miss(y, 2, forced=2), [9., 0.5])
        assert_array_equal(uniform_miss(y, 2, forced=np.int64(0)), [0., 0.])

    def test_gap_to_discovered_maximum_not_largest_remaining(self):
        a, b = np.array([100, 99, 1]), np.array([-10, 1, 0])
        score = lambda i, j: (uniform_miss(a, 1, i)[0] + uniform_miss(b, 1, j)[0]) / 2
        self.assertEqual(score(0, 1), 4.5)
        self.assertEqual(score(2, 0), 49.5)
        # Scoring the largest remaining site would reverse this ordering.
        self.assertGreater((99 + 10) / 2, (100 + 1) / 2)

    def test_invalid_budget_or_first_site(self):
        for budget, first in [(True, None), (4, None), (1, -1), (2, 3), (2, 1.5)]:
            with self.assertRaises(ValueError):
                uniform_miss(np.ones(3), budget, first)


class CoverageTests(unittest.TestCase):
    def test_centroid_then_farthest_from_paid_set(self):
        xyz = np.array([[0., 0., 0.], [3., 0., 0.], [3., 4., 0.]])
        d = np.array([[0., 3., 5.], [3., 0., 4.], [5., 4., 0.]])
        assert_allclose(coverage(xyz, d, []), [-52 / 9, -25 / 9, -73 / 9])
        assert_allclose(coverage(xyz + 20, d, [1]), [3, 0, 4])
        assert_allclose(coverage(xyz, d, [2, 1]), [3, 0, 0])

    def test_opening_keeps_centroid_ties_in_a_translated_symmetric_catalogue(self):
        # The two center points have equal squared distance to the centroid.
        for radius in (0, 4, 50):
            xyz = np.array([[x, 0., z] for x in (.1, .2) for z in range(-radius, radius + 1)])
            d = np.linalg.norm(xyz[:, None] - xyz[None], axis=-1)
            scores = coverage(xyz, d, [])
            with self.subTest(n=len(xyz)):
                self.assertEqual(scores.argmax(), radius)
                self.assertEqual(scores[radius], scores[radius + len(xyz) // 2])

    def test_rounded_sites_stay_distinct_even_if_every_score_ties(self):
        xyz, d = np.ones((3, 3)), np.zeros((3, 3))
        assert_array_equal(coverage(xyz, d, [2, 0]), np.zeros(3))
        with self.assertRaises(ValueError):
            coverage(xyz, d, [1, 1])


class RidgeAndGPTests(unittest.TestCase):
    def test_weighted_ridge_with_unpenalized_intercept_and_residual_scale(self):
        # The first specimen has one site, the second has two. Both weigh 1/2.
        x = np.array([[0.], [2.], [2.]])
        y = np.array([1., 5., 7.])
        model = fit(x, y, np.array([.5, .25, .25]), 3.)
        slope = 2.5 / 1.001
        query = np.array([[0.], [1.], [2.]])
        expected = 3.5 + slope * np.array([-1., 0., 1.])
        x[:] = 99
        y[:] = 99
        assert_allclose(model.mean(query), expected, atol=1e-14)
        mean, sigma = model.posterior(query, np.zeros((3, 3)), [], [])
        assert_allclose(mean, expected)
        assert_allclose(sigma, np.full(3, math.sqrt(.5 + (2.5 - slope) ** 2)))

    def test_zero_residual_variance_preserves_exact_constant(self):
        x = np.arange(6.).reshape(3, 2)
        y = np.full(3, -7.3)
        model = fit(x, y, np.full(3, 1 / 3), 1.)
        mean, sigma = model.posterior(x, np.zeros((3, 3)), [1], [1e6])
        assert_array_equal(mean, y)
        assert_array_equal(sigma, np.zeros(3))

    def test_latent_variance_at_coincident_sites_and_physical_length_scale(self):
        model = fit(np.zeros((2, 1)), np.array([-1., 1.]), [.5, .5], 3.)
        # At this physical separation the squared-exponential correlation is 1/2.
        d = 3 * math.sqrt(2 * math.log(2))
        distances = np.array([[0., 0., d], [0., 0., d], [d, d, 0.]])
        mean, sigma = model.posterior(np.zeros((3, 1)), distances, [0], [-3.])
        assert_allclose(mean, [-300 / 101, -300 / 101, -150 / 101])
        assert_allclose(sigma ** 2, [1 / 101, 1 / 101, 76 / 101], atol=2e-15)

    def test_zero_reading_is_feedback_and_next_specimen_starts_empty(self):
        model = fit(np.zeros((2, 1)), [5., 9.], [.5, .5], 1.)
        x, d = np.zeros((1, 1)), np.zeros((1, 1))
        mean, sigma = model.posterior(x, d, [0], [0.])
        assert_allclose(mean, [7 / 101])
        assert_allclose(sigma, [2 / math.sqrt(101)])
        prior, spread = model.posterior(x, d, [], [])
        assert_array_equal(prior, [7.])
        assert_array_equal(spread, [2.])

    def test_distinct_coincident_observations_and_prefix_permutation(self):
        model = fit(np.zeros((2, 1)), [-1., 1.], [.5, .5], 1.)
        x, d = np.zeros((3, 1)), np.zeros((3, 3))
        for paid, values in (([0, 2], [3., -1.]), ([2, 0], [-1., 3.])):
            mean, sigma = model.posterior(x, d, paid, values)
            assert_allclose(mean, np.full(3, 200 / 201))
            assert_allclose(sigma, np.full(3, 1 / math.sqrt(201)))

    def test_invalid_kernel_and_paid_records_are_never_silently_repaired(self):
        x = np.zeros((3, 1))
        model = fit(np.zeros((2, 1)), [-1., 1.], [.5, .5], 1.)
        # The unpaid site cannot coincide with two sites that are far apart.
        d = np.array([[0., 50., 0.], [50., 0., 0.], [0., 0., 0.]])
        with self.assertRaises(ValueError):
            model.posterior(x, d, [0, 1], [0., 0.])
        with self.assertRaises((ValueError, np.linalg.LinAlgError)):
            model.posterior(x, d, [0, 1, 2], [0., 0., 0.])
        for paid, values in [([1, 1], [1., 2.]), ([0], []), ([-1], [1.]),
                             ([3], [1.]), ([1], [np.nan]), ([0.5], [1.])]:
            with self.assertRaises(ValueError):
                model.posterior(x, d, paid, values)

    def test_bad_training_inputs(self):
        for w, scale in [([1., 1.], 2.), ([2., -1.], 2.), ([.5, .5], 0.)]:
            with self.assertRaises(ValueError):
                fit(np.zeros((2, 1)), [-1., 1.], w, scale)


class ExactScoreTieTests(unittest.TestCase):
    def setUp(self):
        rng = np.random.default_rng(3)
        self.x = np.tile(rng.normal(size=8), (5, 1))
        self.model = ResidualModel(0., rng.normal(size=8), 1., 1.)

    def test_equal_descriptors_disable_row_position_as_a_tiebreaker(self):
        for bad_width in (1, 7, 9):
            with self.assertRaises(ValueError):
                self.model.mean(np.zeros((5, bad_width)))
        score = np.abs(self.model.mean(self.x))
        self.assertEqual(score.argmax(), 0)
        assert_array_equal(score, np.full(5, score[0]))

    def test_coincident_sites_with_the_same_features_tie_after_purchase(self):
        mean, sigma = self.model.posterior(self.x, np.zeros((5, 5)), [1], [-7.])
        assert_array_equal(mean, np.full(5, mean[0]))
        assert_array_equal(sigma, np.full(5, sigma[0]))

    def test_residual_variance_matches_individually_scored_training_rows(self):
        rng = np.random.default_rng(0)
        x = rng.normal(size=(5, 8))
        x[4] = x[0]
        y = rng.normal(size=5)
        weights = np.full(5, .2)
        model = fit(x, y, weights, 1.)
        single = np.array([model.mean(row[None])[0] for row in x])
        self.assertEqual(model.variance, weights @ np.square(y - single))

    def test_gp_correction_preserves_ties_for_either_solve_layout(self):
        # Four observations followed by five identical candidates. A zero
        # prior isolates roundoff in the GP correction from the ridge score.
        rng = np.random.default_rng(0)
        xyz = rng.normal(size=(5, 3))
        xyz = np.vstack((xyz, np.repeat(xyz[-1:], 4, axis=0)))
        d = np.linalg.norm(xyz[:, None] - xyz[None], axis=-1)
        values = rng.normal(size=4)
        model = ResidualModel(0., np.zeros(1), 1., 1.)
        actual_solve = np.linalg.solve

        def column_major(a, b):
            return np.asfortranarray(actual_solve(a, b))

        for solve in (actual_solve, column_major):
            with self.subTest(layout=solve.__name__), patch.object(np.linalg, "solve", solve):
                mean, sigma = model.posterior(np.zeros((9, 1)), d, np.arange(4), values)
                assert_array_equal(mean[4:], np.full(5, mean[4]))
                assert_array_equal(sigma[4:], np.full(5, sigma[4]))


class ImprovementTests(unittest.TestCase):
    def test_zero_spread_and_two_outcome_example(self):
        outcomes = np.array([-11., 0., 20., 10.])
        gains = improvement(outcomes, np.zeros(4), 10.)
        assert_array_equal(gains, [1., 0., 10., 0.])
        self.assertLess(np.abs(outcomes[1:3]).mean(), abs(outcomes[0]))
        self.assertGreater(gains[1:3].mean(), gains[0])

    def test_opening_and_sign_symmetry(self):
        sigma = np.array([0., .5, 2., 4.])
        assert_allclose(improvement(np.zeros(4), sigma, 0.), sigma * math.sqrt(2 / math.pi))
        mean = np.array([-1., -5., 2., 3.5])
        assert_allclose(improvement(mean, sigma, 2.), improvement(-mean, sigma, 2.))

    def test_both_normal_tails_against_quadrature(self):
        # Integrate the positive gains directly on either side of the incumbent.
        nodes, weights = np.polynomial.legendre.leggauss(64)
        z = 6 * (nodes + 1)
        for mu, incumbent in [(0., 8.), (1.5, 2.), (3., 0.5)]:
            plus = np.exp(-.5 * (incumbent + z - mu) ** 2)
            minus = np.exp(-.5 * (incumbent + z + mu) ** 2)
            expected = 6 * np.dot(weights, z * (plus + minus)) / math.sqrt(2 * math.pi)
            got = improvement(np.array([mu]), np.array([1.]), incumbent)
            assert_allclose(got, [expected], rtol=2e-11, atol=0)

    def test_negative_spread_or_incumbent(self):
        for sigma, incumbent in [([-1.], 0.), ([0.], -1.), ([np.inf], 0.)]:
            with self.assertRaises(ValueError):
                improvement(np.zeros(1), sigma, incumbent)
