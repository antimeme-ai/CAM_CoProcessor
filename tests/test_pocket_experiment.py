from unittest import TestCase
from unittest.mock import patch

import numpy as np
from numpy.testing import assert_array_equal

from scripts.pockets import experiment as ex
from scripts.pockets.data import Exposure, Key, Specimen
from scripts.pockets.replay import Method


def artificial():
    rng = np.random.default_rng(413)

    def specimen(f, c, i, n):
        return Specimen(
            Key(f, c, i, 0), rng.normal(size=(n, 3)), rng.normal(size=(n, 5)), rng.normal(size=n)
        )

    train = [specimen(1, c, 1, 20 + c) for c in (0, 1)]
    test = [specimen(2, c, 1, 20) for c in (0, 1)]
    return train, test


class Experiment(TestCase):
    @classmethod
    def setUpClass(cls):
        cls.train, cls.test = artificial()
        cls.study = ex.evaluate(cls.train, cls.test, Exposure.FULL, (11, 23), 2)

    def test_matched_budgets_and_identical_charged_openings(self):
        study = self.study
        self.assertEqual(len(study.outcomes), 2 * 2 * (6 + 10 * 2))
        self.assertEqual(len(study.diagnostics), 2 * 8)
        self.assertEqual(study.failures(), 0)
        openings = [set(), set()]
        for (method, seed, common, j), row in study.outcomes.items():
            self.assertEqual(len(row.misses), 16)
            self.assertTrue(np.all(np.diff(row.misses) <= 1e-12))
            if method == Method.UNIFORM:
                self.assertEqual(len(row.ids), 0)
            else:
                self.assertEqual(len(set(row.ids)), 16)
            if common:
                openings[j].add(round(row.misses[0], 10))
        self.assertTrue(all(len(o) == 1 for o in openings))
        self.assertEqual(study.cube(Method.RIDGE, False).shape, (1, 2, 16))
        self.assertEqual(study.cube(Method.JOINT, True).shape, (2, 2, 16))
        self.assertEqual(len(study.comparisons()), 12)
        for seed in study.seeds:
            for method in (Method.BLIND_DIRECT, Method.BLIND_JOINT):
                d = study.diagnostics[method, seed]
                self.assertEqual((d.score_changes, d.rank_changes, d.choice_changes), (0, 0, 0))
            for j in range(2):
                paths = study.outcomes
                ids = paths[Method.STATIC, seed, False, j].ids
                self.assertEqual(paths[Method.JOINT, seed, False, j].ids[0], ids[0])
                common = paths[Method.STATIC, seed, True, j].ids
                assert_array_equal(common[1:], [i for i in ids if i != common[0]][:15])

    def test_group_integrity(self):
        with self.assertRaises(ValueError):
            ex.evaluate(self.train, self.train, Exposure.XYZ, (11,), 1)
        with self.assertRaises(ValueError):
            ex.evaluate(self.train, self.test * 2, Exposure.FULL, (11,), 1)
        with self.assertRaises(ValueError):
            ex.evaluate(self.train, self.test, Exposure.FULL, (11, 11), 1)
        with self.assertRaises(ValueError):
            ex.evaluate(
                self.train,
                [s._replace(key=s.key._replace(systematic=1)) for s in self.test],
                Exposure.FULL,
                (11,),
                1,
            )

    def test_failed_trials_remain_in_denominator(self):
        with patch.object(ex.learner, "fit", side_effect=FloatingPointError("overflow")):
            study = ex.evaluate(self.train, self.test, Exposure.FULL, (11,), 1)
        self.assertEqual(len(study.outcomes), 2 * 2 * 16)
        self.assertEqual(study.failures(), 2 * 2 * 10)
        self.assertTrue(np.isnan(study.cube(Method.JOINT, False)).all())
        self.assertTrue(all(value is None for value in study.comparisons().values()))
        self.assertFalse(study.passed())
        self.assertTrue(np.isfinite(study.cube(Method.GP_EI, False)).all())

    def test_one_gp_numerical_failure_does_not_hide_the_other_scores(self):
        with patch.object(
            ex.baselines.ResidualModel, "posterior", side_effect=ValueError("invalid K")
        ):
            study = ex.evaluate(self.train, self.test, Exposure.XYZ, (11,), 1)
        self.assertEqual(study.failures(), 3 * 2 * 2)
        self.assertFalse(study.passed())
        self.assertTrue(np.isfinite(study.cube(Method.RIDGE, True)).all())
        self.assertIsNone(study.comparisons()[Method.GP_EI, False])
        self.assertIsNotNone(study.comparisons()[Method.RAW, False])

    def test_a_short_or_incomplete_positive_run_is_ineligible(self):
        # Even complete success on a shortened recipe cannot support the
        # primary decision. Synthetic scores isolate the screen from fitting.
        a = self.train[0]
        held = [a._replace(key=key) for key, _ in ex.random_catalogues(2)]
        study = ex.evaluate(self.train, held, Exposure.FULL, batches=1)
        for key, row in study.outcomes.items():
            value = float(key[0] != Method.JOINT)
            study.outcomes[key] = row._replace(misses=np.full(16, value))
        self.assertTrue(all(c.passed for c in study.comparisons().values()))
        self.assertFalse(study.passed())
        # Now provide a complete protocol to isolate the missing-trial check.
        study.batches = 600
        study.training = ex.random_catalogues(1)
        study.sizes = (200,) * 6
        self.assertTrue(study.passed())
        study.outcomes.pop((Method.SHUFFLED, 11, True, 0))
        self.assertFalse(study.passed())

    def test_ranking_diagnostic_precedes_conversion_to_micrometres(self):
        from scripts.pockets.data import Scale

        a = self.train[0]
        line = np.column_stack((np.arange(9), np.zeros((9, 2))))
        sample = a._replace(xyz=line, process=a.process[:9], y=a.y[:9])
        scale = Scale(Exposure.XYZ, np.zeros(3), np.ones(3), 1.0, 1.5)
        first = np.zeros(9)
        first[1], first[3] = 0.1, np.nextafter(0.1, np.inf)
        second = first.copy()
        second[1], second[3] = first[3], first[1]
        with patch.object(
            ex, "predict", side_effect=[(v, np.zeros((9, 4))) for v in (first, second)]
        ):
            entry = ex._fixed_probe(None, scale, scale.public(sample), sample.y)
        diag = ex.spread([entry])
        self.assertEqual((diag.score_changes, diag.rank_changes, diag.choice_changes), (1, 1, 1))
        self.assertAlmostEqual(diag.score_rms, np.std([0.15, 0.15, 0.0, 0.0, 0.0]))
