from unittest import TestCase

import numpy as np
from numpy.testing import assert_allclose

from scripts.pockets.metrics import Representation, contrast, spectrum, spread


class Metrics(TestCase):
    def setUp(self):
        self.groups = np.array([0, 0, 0, 1, 1, 1])
        self.base = np.full((5, 6), 20.0)

    def check(self, benefit):
        return contrast(self.base, self.base + np.asarray(benefit), self.groups)

    def test_require_every_stratum_seed_and_leave_one_out_and_a_majority(self):
        # Mean +1. One losing stratum excludes a recommendation.
        c = self.check([4, 4, 4, -3, -3, 0])
        self.assertAlmostEqual(c.mean, 1.0)
        assert_allclose(c.strata, [4.0, -2.0])
        self.assertEqual((c.wins, c.ties, c.losses), (3, 1, 2))
        self.assertFalse(c.passed)
        self.assertFalse(self.check([3, 3, 3, 1, 1, -3]).passed)
        self.assertFalse(self.check([40, -2, -2, 1, 1, 1]).passed)
        self.assertFalse(self.check([4, -1, -1, 4, -1, -1]).passed)
        self.assertFalse(self.check(np.array([1.0, 1.0, 1.0, 1.0, -1.0])[:, None]).passed)
        self.assertFalse(self.check([1e-7] * 6).passed)
        c = self.check([1, 4, 5, 3, -1, 0])
        self.assertTrue(c.passed)
        assert_allclose(c.leave_one_out, [2.2, 1.6, 1.4, 1.8, 2.6, 2.4])
        self.assertEqual((c.wins, c.ties, c.losses), (4, 1, 1))

    def test_average_seeds_per_specimen_and_keep_absent_strata_unassessed(self):
        base = np.array([[10, 10], [4, 2]])
        out = contrast(base, np.array([[20, 11]]), np.array([0, 0]))
        assert_allclose(out.specimens, [13.0, 5.0])
        assert_allclose(out.seeds, [5.5, 12.5])
        self.assertFalse(out.passed)
        self.assertTrue(np.isnan(out.strata[1]))
        self.assertIsNone(contrast(base, np.array([[20, np.nan]]), np.array([0, 1])))

    def test_controlling_one_technique_that_loses_one_stratum_blocks_recommendation(self):
        nominal = [self.check([1] * 6) for _ in range(12)]
        self.assertTrue(all(c.passed for c in nominal))
        nominal[9] = self.check([10, 10, 10, 1, 1, -3])
        self.assertGreater(nominal[9].mean, 0)
        self.assertFalse(nominal[9].passed)

    def test_constant_and_between_only_vectors_are_not_site_variation(self):
        z = np.full((200, 4), 0.1)
        self.assertEqual(spectrum([z, z.copy()]), (0.0, 0.0))

        def item(values):
            return Representation(values, np.zeros(200), np.zeros(200))

        flat = spread([item(z), item(-z)])
        self.assertEqual(flat.within_trace, 0.0)
        self.assertAlmostEqual(flat.pooled_trace, 0.04)
        self.assertAlmostEqual(flat.pooled_rank, 1.0)
        self.assertEqual(flat.within_rank, 0.0)
        self.assertEqual(flat.fraction, 0.0)
        self.assertTrue(np.isnan(spread([item(z), item(z)]).fraction))

    def test_effective_rank_and_candidate_assignment(self):
        x = np.array([[0, 1], [1, 0], [0, -1], [-1, 0]], dtype=float)
        a = Representation(x, [0, 1, 2, 3], [1, 0, 2, 3])
        b = Representation(x + 2, [-1, -2, -3, -4], [-2, -1, -3, -4])
        d = spread([a, b])
        self.assertAlmostEqual(d.within_trace, 1.0)
        self.assertAlmostEqual(d.pooled_trace, 3.0)
        self.assertAlmostEqual(d.within_rank, 2.0)
        self.assertAlmostEqual(d.fraction, 1 / 3)
        self.assertAlmostEqual(d.score_rms, np.sqrt(1.25))
        self.assertEqual((d.score_changes, d.rank_changes, d.choice_changes), (2, 2, 1))
