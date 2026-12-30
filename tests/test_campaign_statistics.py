"""Task comparisons preserve exact ties and the unit of resampling."""

import os
import unittest
from fractions import Fraction
from pathlib import Path

import numpy as np

from scripts.campaign import evaluate, registry, scores, sealed, statistics
from scripts.campaign.registry import Arm, Model


def quantile(values, q):
    ordered = sorted(values)
    i, j = divmod((len(values) - 1) * q, 40)
    return Fraction((40 - j) * ordered[i] + j * ordered[i + 1], 40)


class Resample(unittest.TestCase):
    def test_exact_paired_samples_against_slow_integer_oracle(self):
        big = 2**74
        x = np.array(
            [
                [-1, big, 0, 9, 0],
                [1, -big + 1, 0, 9, 0],
                [1, 3, 7, -4, 0],
                [1, -2, -7, 4, 0],
            ],
            dtype=object,
        )
        rng = np.random.default_rng(np.random.SeedSequence([5417, 5, 0, 1, 0, 0, 0]))
        ids = rng.integers(0, 4, (10000, 4))
        sample = statistics.weights(0, 1, 4)
        q = statistics.paired(x, 7, sample)
        np.testing.assert_equal(q.wins, [3, 2, 1, 3, 0])
        np.testing.assert_equal(q.ties, [0, 0, 2, 0, 4])
        np.testing.assert_equal(q.losses, [1, 2, 1, 1, 0])
        for k, t in enumerate(x.T):
            self.assertEqual(q.mean[k], sum(t) / 28)
            sums = [sum(t[i]) for i in ids]
            self.assertEqual(q.low[k], float(quantile(sums, 1) / 28))
            self.assertEqual(q.high[k], float(quantile(sums, 39) / 28))
        # Equal task weights. Every draw of a signed pair costs exactly one.
        sample = np.tile([1, 1, 0, 2], (10000, 1))
        z = x[:, 1:2].copy()
        z[3] = 0
        out = statistics.paired(z, 1, sample)
        self.assertEqual(out.high[0], 0.25)
        self.assertEqual(out.low[0], 0.25)

    def test_exact_zero_across_a_percentile_boundary(self):
        x = np.array([[39], [-1]])
        for i, j in [(250, 0), (249, 1)]:
            weights = np.tile([2, 0], (10000, 1))
            weights[:i] = [0, 2]
            # if 250 low draws, lower tail lies between -1 and 39
            self.assertGreater(statistics.paired(x, 1, weights).low[0], 0)
            weights[: 10000 - i] = [0, 2]
            u = statistics.paired(x, 1, weights)
            # q=.975 is 9749.025 of 9999. At 9750 negative draws, exactly zero.
            self.assertEqual(u.high[0], -j)

    def test_never_draw_rows_per_repeat(self):
        w = statistics.weights(0, 0, 12)
        self.assertEqual(w.shape, (10000, 12))
        self.assertTrue(np.all(w.sum(1) == 12))
        for x, d, a in [
            (np.ones((11, 2), int), 1, w),
            (np.ones((12, 2), float), 1, w),
            (np.ones((12, 2), int), 0, w),
            (np.ones((12, 2), int), 1, w[:100]),
            (np.ones((12, 2), int), 1, np.zeros_like(w)),
            (np.full((12, 2), 1 << 100, object), 1, w),
        ]:
            with self.assertRaises((ValueError, OverflowError)):
                statistics.paired(x, d, a)

    def test_heterogeneous_start_count_and_variation(self):
        net = np.array(
            [[[9, 3, 6], [12, 9, 3], [6, 9, 6]], [[-4, -3, 1], [9, 9, 9], [-6, 9, 12]]],
            np.int64,
        )
        total, log_variance, start_variance = statistics.within(net, 3)
        np.testing.assert_equal(total, net.sum((1, 2)))
        q = net / 3
        np.testing.assert_allclose(log_variance + start_variance, q.var((1, 2)))
        np.testing.assert_allclose(log_variance, q.mean(2).var(1))
        np.testing.assert_allclose(start_variance, q.var(2).mean(1))
        a, b, c = statistics.within(net[:, :, :1], 3)
        np.testing.assert_equal(a, net[:, :, 0].sum(1) * 3)
        np.testing.assert_allclose(b, q[:, :, 0].var(1))
        np.testing.assert_array_equal(c, 0)
        with self.assertRaises(OverflowError):
            statistics.within(net * 10**17, 1)
        with self.assertRaises(ValueError):
            statistics.within(net[:, :, :2], 1)
        with self.assertRaises((ValueError, TypeError)):
            statistics.within(net, 1.5)

    def test_exact_zero_variance_within_replicates_and_identical_log_sums(self):
        same = np.array([64924895564032, 64800000000000, 64800000000000], np.int64)
        _, _, start = statistics.within(np.tile(same[None, :, None], (1, 1, 3)), 10**12)
        self.assertEqual(start[0], 0)
        permute = np.array([[same, np.roll(same, 1), np.roll(same, 2)]])
        _, logs, _ = statistics.within(permute, 10**12)
        self.assertEqual(logs[0], 0)
        single = np.array([[[3 * 10**18, 3 * 10**18, 3 * 10**18]]], np.int64)
        _, logs, start = statistics.within(single, 10**12)
        self.assertEqual(logs[0], 0)
        self.assertEqual(start[0], 0)

    def test_zero_opportunity_task_remains(self):
        net = np.array([[20, 19, 20], [30, 35, 38]])
        use = statistics.recovery(net, 0, 2)
        np.testing.assert_equal(use, [0, 0.5, 1])
        self.assertTrue(np.isnan(statistics.recovery(net[:1], 0, 2)).all())
        with self.assertRaises(ValueError):
            statistics.recovery(net, 0, 1)


DEV = os.environ.get("CAM_CAMPAIGN_DEV")


@unittest.skipUnless(DEV, "specify development evaluation root")
class Rehearsal(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        p = Path(DEV)
        ledger = sealed.Ledger.open(p / "offers", 0)
        cls.archive = evaluate.validated(p / "bills", ledger)

    def test_paired_statistics_and_settings(self):
        net = []
        for f in (0, 1):
            cohort = statistics.gather(self.archive, f, 512)
            x = cohort.panel(13, 0)
            self.assertEqual(x.cash.shape, (12, 109))
            self.assertEqual(x.den, 2 * scores.DEN[0] * 9)
            np.testing.assert_equal(x.cash[:, 0], int(668 * x.den // 10))
            self.assertEqual(x.opportunity, 4)
            self.assertEqual(cohort.panel(14, 1).opportunity, 8)
            self.assertEqual(x.initial_den, 6)
            a = registry.methods(512).index(registry.PRIMARY)
            self.assertEqual(x.initial[:, a].sum(), (-132266, -141337)[f])
            net.append(x.cash[:, a] / x.den)
            for m in registry.methods(512):
                j = registry.methods(512).index(m)
                ids = sealed.where(512, m)
                group = cohort.sheet
                q = group.value[:, 0, 0][:, ids, 0].reshape(12, -1)
                np.testing.assert_allclose(x.cash[:, j] / x.den, q.mean(1))
                np.testing.assert_allclose(
                    x.log_var[:, j] + x.start_var[:, j], q.var(1), atol=1.0e-13
                )
                if m.model.arm == Arm.DIRECT:
                    self.assertTrue(np.all(x.log_var[:, j] == 0))
                if m.model.starts == 1:
                    np.testing.assert_equal(x.start_var[:, j], 0)
                if m.model == Model(Arm.FIXED_SVD):
                    alt = Model(Arm.SVD_MATCH).method(m.view)
                    z = registry.methods(512).index(alt)
                    np.testing.assert_equal(x.cash[:, z], x.cash[:, j])
        self.assertAlmostEqual(np.mean(net), 69.793993, places=6)

    def test_reject_incomplete_or_duplicate_work(self):
        items = dict(self.archive)
        key = next(k for k in items if k.n == 512 and k.index == 1)
        del items[key]
        with self.assertRaises(ValueError):
            statistics.gather(items, 1, 512)
