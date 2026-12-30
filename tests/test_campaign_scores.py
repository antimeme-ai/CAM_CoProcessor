"""Score issued decisions and only fill empty comparison slots."""

import unittest
from pathlib import Path

import numpy as np

from scripts.campaign import bridge, controls, population, registry, scores, sealed
from scripts.campaign.issue import View
from scripts.campaign.registry import Arm, Model
from scripts.campaign.scores import Metric as M


def policy(n):
    return np.zeros((2, len(sealed.axis(n)), 285), np.uint8)


def where(arm, view=View.COMPLETE, source=None):
    return sealed.where(512, Model(arm, source).method(view))[0]


class Arrangement(unittest.TestCase):
    def test_paired_contrasts(self):
        for size in (64, 512, 4096):
            axis = sealed.axis(size)
            other = scores.paired(size)
            for i, (key, j) in enumerate(axis):
                arm, side = divmod(key, 100)
                source, view = divmod(side, 10)
                if view >= 2:
                    self.assertEqual(
                        axis[other[i]], (arm * 100 + 10 + int(arm == 10), j)
                    )
                elif source > 1:
                    self.assertEqual(axis[other[i]], (arm * 100 + 10 + view, j))
                elif view == 1 and (key - 1, j) in axis:
                    self.assertEqual(axis[other[i]], (key - 1, j))
                else:
                    self.assertEqual(other[i], -1)

    def test_exact_rates(self):
        self.assertEqual(scores.DEN, (500_000_000_000, 256_000_000_000_000))

    def test_invalid_inputs(self):
        law = population.task(0, 0, 0)
        code = policy(64)
        code[0, 8] = controls.schedule(1, 13)
        for codes, fee in [
            (code, 13),
            (code[:, 9:], 14),
            (policy(64), 15),
            (policy(512), 13),
        ]:
            with self.assertRaises(ValueError):
                scores.play(codes, law, fee, 64)


@unittest.skipUnless(
    Path("target/release/cam-campaign").is_file(), "build cam-campaign"
)
class Scoring(unittest.TestCase):
    def test_constant_type_law_and_copied_controls(self):
        # Every type 2 earns +2.6 on inspection, every 3 costs 4.6 in expectation.
        law = np.tile(np.array([[20, 30, 50], [80, 11, 9]], np.uint8), (8, 1, 1))
        code = policy(512)
        i = where(Arm.JEPA7, View.ERASE)
        j = where(Arm.JEPA7, View.SHARED)
        code[1, i] = controls.schedule(1, 14)
        played = scores.play(code, law, 14, 512)
        self.assertTrue(np.all(code[:, :9] == 0))
        self.assertEqual(played.value.shape, (2, 2, 181, len(M)))
        self.assertGreater(played.unique, 2)
        self.assertLessEqual(played.unique, 9)
        self.assertEqual(played.half.dtype, np.int64)
        for draw, den in enumerate(scores.DEN):
            a = played.value[:, draw]
            np.testing.assert_array_equal(
                played.half[:, draw] / (2 * den), a[:, :, M.NET]
            )
            for which in (4, 5, 6, 7, 8):
                np.testing.assert_allclose(a[:, which, M.NET], 64.8 + 1.6 * 2.6)
                np.testing.assert_allclose(a[:, which, M.POINTS], 5.6)
                np.testing.assert_allclose(a[:, which, M.STROKES], 7.2 - 1.6 * 0.8)
                np.testing.assert_allclose(a[:, which, M.LOSS1 : M.LATCH + 1], 0)
            np.testing.assert_allclose(a[:, 0, M.NET], 64.8)
            np.testing.assert_allclose(a[:, 2, M.NET], 61.6)
            np.testing.assert_allclose(a[:, :, M.PASSES], 3.2)
            np.testing.assert_allclose(a[:, :, M.DECLARATIONS], 3.2)
            np.testing.assert_allclose(a[:, 0, M.STOP], 0.9728)
            np.testing.assert_allclose(a[:, 0, M.FIRST], 0.9728 * 2.6)
            np.testing.assert_allclose(a[:, 0, M.REPLY], 0)
            np.testing.assert_allclose(a[:, 2, M.REACH1], 0.0256)
            np.testing.assert_allclose(a[:, 2, M.REACH2], 0.9728)
            np.testing.assert_allclose(a[:, 2, M.LAST], 0.9728)
            np.testing.assert_allclose(a[:, :, M.INVEST], 0)
            np.testing.assert_allclose(a[:, :, M.SAVE], 0)
            np.testing.assert_equal(a[1, i], a[1, 2])
            np.testing.assert_equal(a[0, i], a[0, 0])
            self.assertTrue(np.isnan(played.change[:, draw, j]).all())
            np.testing.assert_allclose(played.change[0, draw, i], 0)
            np.testing.assert_allclose(
                played.change[1, draw, i], [119, 33, 84, 0, 0.9728, 0]
            )

    def test_repeated_logs_starts_and_physical_totals(self):
        n = 64
        law = population.task(0, 1, 4)
        control = controls.informed(law, 13, 0).code[0]
        code = policy(n)
        ids = sealed.where(n, registry.PRIMARY)
        code[:, ids] = np.stack(
            [
                [control, controls.schedule(2, 13), controls.schedule(1, 13)],
                [controls.schedule(1, 13), control, controls.schedule(0, 13)],
            ]
        )
        result = scores.play(code, law, 13, n)
        for r in range(2):
            rows = bridge.audit(code[r, ids], 13)
            for draw in range(2):
                w = population.weights(law, draw)
                for i, key in enumerate(ids):
                    val = result.value[r, draw, key]
                    self.assertEqual(
                        result.half[r, draw, key], int(w @ bridge.bills(rows[i], 13))
                    )
                    for k in range(4):
                        self.assertAlmostEqual(val[1 + k], w @ rows[i, :, k] / w.sum())
                    lost = val[M.LOSS1 : M.LATCH + 1].sum()
                    self.assertAlmostEqual(
                        lost + val[M.NET], result.value[r, draw, (4, 8)[draw], M.NET]
                    )
