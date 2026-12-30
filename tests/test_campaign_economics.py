"""A policy can take a long time to pay for its own training observations."""

import os
import unittest
from pathlib import Path

import numpy as np

from scripts.campaign import economics, evaluate, registry, sealed, statistics
from scripts.campaign.registry import Arm, Model


class Recovery(unittest.TestCase):
    def test_integer_crossing_and_strict_erosion(self):
        big = 2**80
        for upfront, gain, first, erosion in [
            (-20, 3, 7, -1),
            (-6, 3, 2, -1),
            (-1, 0, -1, -1),
            (-1, -1, -1, -1),
            (0, -1, 0, 1),
            (3, -1, 0, 4),
            (1, -2, 0, 1),
            (0, 0, 0, -1),
            (7, 1, 0, -1),
            (-big - 1, big, 2, -1),
            (-big, 1, big, -1),
            (big, -1, 0, big + 1),
            (-np.int64(2**62), np.int64(1), 2**62, -1),
        ]:
            self.assertEqual(economics.cross(upfront, gain), (first, erosion))
        with self.assertRaises((ValueError, TypeError)):
            economics.cross(-1, 1.9)

    def test_pool_the_costs_and_gains_then_cross(self):
        # Three tasks require 10, never and 0, pooled deficit 74, gain 5.
        initial = np.array([[-100], [-4], [30]])
        inc = np.array([[10], [-3], [-2]])
        x = economics.recover(initial, inc, 1)
        np.testing.assert_equal(x.times, [[10], [-1], [0]])
        np.testing.assert_equal(x.erosion, [[-1], [-1], [16]])
        np.testing.assert_equal(x.first, [15])
        np.testing.assert_equal(x.expire, [-1])
        np.testing.assert_equal(x.now, [1])
        np.testing.assert_equal(x.never, [1])
        np.testing.assert_equal(x.later, [1])
        np.testing.assert_equal(x.eroding, [1])
        np.testing.assert_equal(x.percentiles, [[10, 10, 10]])
        np.testing.assert_equal(x.after(512), initial + 512 * inc)
        self.assertEqual(x.after(2**75)[0, 0], 10 * 2**75 - 100)
        with self.assertRaises(ValueError):
            x.after(-1)
        with self.assertRaises(ValueError):
            economics.recover(initial[:2], inc, 1)

    def test_pooled_redraw_numerator_and_rare_cancellation(self):
        # Each within-task numerator fits. Their sum and the 51,200-fold
        # cumulative advantage do not. Distinguish horizons 10,000 and 10,001.
        cash = np.full((96, 2), 10**17, np.int64)
        cash[:, 1] += 10**14
        pre = np.full((96, 2), -10 * 10**17, np.int64)
        pre[:, 0] = 0
        pre[0, 1] -= 1
        x = economics.recover(pre, cash - cash[:, 0:1], 2)
        np.testing.assert_equal(x.first, [0, 10001])
        self.assertEqual(x.times[1, 1], 10000)
        self.assertTrue(np.all(np.isnan(x.percentiles[0])))
        self.assertEqual(x.after(51200).sum(0)[1], 96 * (51200 * 10**14 - 10**18) - 1)
        q = x.summary(statistics.weights(0, 0, 96))
        expected = (96 * (51200 * 10**14 - 10**18) - 1) / (96 * 2)
        self.assertEqual(q[-1].mean[1], expected)
        self.assertEqual(q[-1].wins[1], 96)

    def test_mapped_bills(self):
        for m in registry.methods(512):
            x = m.model
            rule = statistics.acquisition(x)
            if x.arm == Arm.DIRECT:
                self.assertEqual(rule, 0)
            elif x.arm == Arm.ALWAYS or x.source in (1, 6):
                self.assertEqual(rule, 1)
            else:
                self.assertEqual(rule, x.source or 2)


DEV = os.environ.get("CAM_CAMPAIGN_DEV")


@unittest.skipUnless(DEV, "specify development evaluation root")
class Observed(unittest.TestCase):
    def test_training_uses_actual_productive_charges_at_both_prices(self):
        p = Path(DEV)
        ledger = sealed.Ledger.open(p / "offers", 0)
        sample = statistics.gather(evaluate.validated(p / "bills", ledger), 0, 512)
        h = sample.methods.index(Model(Arm.PRODUCTIVE).method())
        for fee, draw in [(13, 0), (14, 1)]:
            panel = sample.panel(fee, draw)
            a = economics.against(panel, h)
            ids = sample.methods.index(registry.PRIMARY)
            rows = sample.sheet.totals.reshape(12, 3, 6, 6)
            paid = (rows[:, :, 1, 0] - rows[:, :, 2, 0]).sum(1) / 6
            np.testing.assert_allclose((a.upfront[:, ids] / a.den).astype(float), paid)
            np.testing.assert_equal(a.times[:, h], 0)
            np.testing.assert_equal(a.erosion[:, h], -1)
            np.testing.assert_equal(a.after(51200)[:, h], 0)
            for i, (before, delta) in enumerate(
                zip(
                    paid,
                    (panel.cash[:, ids] - panel.cash[:, h]) / panel.den,
                    strict=True,
                )
            ):
                self.assertAlmostEqual(
                    a.after(512)[i, ids] / a.den, before + 512 * delta
                )
                t = a.times[i, ids]
                if before < 0 and delta > 0:
                    self.assertLess(a.after(t - 1)[i, ids], 0)
                    self.assertGreaterEqual(a.after(t)[i, ids], 0)
