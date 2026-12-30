"""Spatial invariants and the difference between misregistration and drift."""

import unittest
from dataclasses import replace
from math import sqrt

import numpy as np

from scripts.drift import chord as c

R = np.array([[0, 1, 0], [0, 0, 1], [1, 0, 0]], dtype=float)
P = np.rot90(np.arange(25).reshape(5, 5)).ravel()


def laser(n=11, ppm=4):
    xyz = np.column_stack([np.arange(n) * 0.02, np.zeros(n), np.full(n, 0.5)])
    xyz[n - 6] = [0.02, 0.0, 0.5]
    xyz[n - 1] = [0.02, 0.520, 0.5]
    if n == 36:
        xyz[5] = [0.02, 0.0, 0]
        xyz[10] = [0.02, 0.520, 0]
    points = xyz.copy()
    points[-1, 1] *= 1 + ppm / 1.0e6
    cov = np.tile(np.diag([20.0, 2.0, 50.0]) * 1e-14, (n, 1, 1))
    cov[-1, 1, 1] = 7e-14
    return c.Track(tuple(range(n)), xyz, points, cov)


def plate():
    grid = np.arange(25)
    points = np.column_stack([83 * (grid % 5), 83 * (grid // 5), np.zeros(25)]).astype(
        float
    )
    points[2] /= 1.003
    points[9] += [0.3, 0.1, -0.5]
    points[16] += [0.1, 0.3, 0.2]
    points[20] += [0, 0.03, 0]
    return points


class Chords(unittest.TestCase):
    def test_template_and_arithmetic(self):
        h = laser()
        bad = h.nominal.copy()
        bad[5, 1] -= 9e-11
        bad[10, 1] += 9e-11
        self.assertEqual(c.tracker(h, bad).code, c.Status.LAYOUT)
        with self.assertRaises(ValueError):
            c.ppm(1e307, 1.0)
        with self.assertRaises(ValueError):
            c.tracker(
                replace(h, cov=np.tile(np.eye(3) * 1.0e308, (11, 1, 1))), h.nominal
            )
        extreme = c.tracker(
            replace(h, cov=np.tile(np.eye(3) * 5.0e307, (11, 1, 1))), h.nominal
        )
        with self.assertRaises(ValueError):
            c.scale(extreme, extreme)

    def test_tracker_frame(self):
        for n in [11, 36]:
            h = laser(n)
            before = c.tracker(h, h.nominal)
            self.assertEqual(before.code, c.Status.VALUE)
            self.assertAlmostEqual(before.ppm, 4, places=8)
            self.assertAlmostEqual(before.length, 0.52 * (1 + 4e-6))
            self.assertAlmostEqual(before.variance / 1e-14, 9)
            x = h.xyz @ R + [50, -2, 7]
            cov = np.einsum("ab,nbc,ci->nai", R.T, h.cov, R)
            after = c.tracker(replace(h, xyz=x, cov=cov), h.nominal)
            self.assertAlmostEqual(after.ppm, before.ppm, places=7)
            self.assertAlmostEqual(c.scale(before, after), sqrt(18) * 0.1 / 0.52)
            other = c.tracker(replace(h, xyz=x), h.nominal)
            self.assertGreater(other.variance, 10 * before.variance)

    def test_strict_price(self):
        self.assertGreater(
            c.ppm(0.520 * 1.0000028, 0.520) - c.ppm(0.520 * 0.9999998, 0.520), 3.0
        )
        self.assertEqual(c.ppm(1.0000028, 1) - c.ppm(0.9999998, 1), 3.000000000086267)
        self.assertEqual(c.ppm(1.0, 1.0), 0.0)
        with self.assertRaises(ValueError):
            c.ppm(1.0, 0.0)

    def test_corrupt_tracker(self):
        h = laser()

        def result(**kw):
            return c.tracker(replace(h, **kw), h.nominal).code

        self.assertEqual(result(stamps=h.stamps[:-1] + (2,)), c.Status.TIME)
        self.assertEqual(result(xyz=h.xyz[:-1]), c.Status.LAYOUT)
        for i in [0, 2, 5, 9, 10]:
            z = h.xyz.copy()
            z[i, 0] = np.nan
            self.assertEqual(result(xyz=z), c.Status.COORDINATE)
        self.assertEqual(result(nominal=h.nominal[::-1]), c.Status.LAYOUT)
        self.assertEqual(result(xyz=np.zeros_like(h.xyz)), c.Status.COORDINATE)
        bad = h.nominal.copy()
        bad[-1, 1] += 0.000001
        self.assertEqual(c.tracker(replace(h, nominal=bad), bad).code, c.Status.LAYOUT)
        self.assertEqual(c.tracker(h, laser(36).nominal).code, c.Status.LAYOUT)

    def test_upper_not_in_lower(self):
        h = laser(36, -10)
        before = c.tracker(h, h.nominal)
        self.assertAlmostEqual(before.ppm, -10.0, places=7)
        h.xyz[-1] = np.nan
        self.assertEqual(c.tracker(h, h.nominal).code, c.Status.COORDINATE)
        low = c.Track(h.stamps[:11], h.nominal[:11], h.xyz[:11])
        self.assertEqual(c.tracker(low, low.nominal).ppm, 0.0)

    def test_missing_covariance_is_not_missing_work(self):
        h = laser()
        for bad in (
            None,
            h.cov[1:],
            h.cov * np.nan,
            np.tile(np.diag([1e-12, 1e-12, -1e-12]), (11, 1, 1)),
            np.tile(np.array([[0, 2, 0], [1, 1, 0], [0, 0, 1.0]]) * 1e-13, (11, 1, 1)),
        ):
            a = c.tracker(replace(h, cov=bad), h.nominal)
            self.assertIsNone(a.variance)
            self.assertIsNone(c.scale(a, a))
            self.assertIsNotNone(a.ppm)
        good = c.tracker(replace(h, cov=h.cov * 0.0), h.nominal)
        self.assertEqual(good.variance, 0.0)
        self.assertEqual(c.scale(good, good), 0.0)

    def test_rotated_plate(self):
        ref = plate()
        v = ref[P] @ R + [123, -37, 4]
        measure = c.plate(v, ref)
        self.assertEqual(measure.code, c.Status.VALUE)
        self.assertAlmostEqual(measure.ppm, 0.0, places=8)
        self.assertAlmostEqual(measure.rms, 0.0, places=10)
        self.assertEqual(measure.rank, 1)
        self.assertGreater(measure.margin, 0.01)
        self.assertTrue(measure.stable)
        # A scale change must remain in the measured quantity.
        z = c.plate(v * (1 + 5e-6), ref)
        self.assertAlmostEqual(z.ppm, 5.0, places=7)
        self.assertGreater(z.rms, 0.0001)
        # A reflection is not an allowed pose correction.
        self.assertEqual(c.plate(v * [1.0, 1.0, -1.0], ref).code, c.Status.REGISTRATION)
        for w in [
            ref,
            np.flipud(ref[P]),
            ref[P].reshape(5, 5, 3).transpose(1, 0, 2).reshape(25, 3),
        ]:
            k = c.plate(w, ref)
            self.assertEqual(k.code, c.Status.REGISTRATION)
            self.assertIsNone(k.ppm)
            self.assertGreater(k.rank, 1)
            self.assertLess(k.margin, 0)

    def test_registration_boundary(self):
        ref = plate()
        xyz = ref[P].copy()
        vec = xyz[0] - xyz[20]
        length = np.linalg.norm(vec)
        xyz[0] += 0.0706 * vec / length
        xyz[20] -= 0.0706 * vec / length
        z = c.plate(xyz, ref)
        self.assertEqual(z.code, c.Status.VALUE)
        self.assertAlmostEqual(z.rms, 0.0706 * sqrt(2 / 25))
        self.assertFalse(z.stable)
        xyz[0] += vec * 1e-6
        xyz[20] -= vec * 1e-6
        z = c.plate(xyz, ref)
        self.assertEqual(z.rank, 1)
        self.assertEqual(z.code, c.Status.REGISTRATION)
        self.assertAlmostEqual(z.rms, (0.0706 + length / 1.0e6) * sqrt(2 / 25))

    def test_plate_invalid_inputs(self):
        ref = plate()
        self.assertEqual(c.plate(ref[:-1], ref).code, c.Status.LAYOUT)
        z = ref[P].copy()
        z[20] = z[0]
        self.assertEqual(c.plate(z, ref).code, c.Status.COORDINATE)
        z = ref[P].copy()
        z[1, 2] = np.inf
        self.assertEqual(c.plate(z, ref).code, c.Status.COORDINATE)
        for bad in [ref[:5], np.zeros((25, 3)), ref * np.nan]:
            with self.assertRaises(ValueError):
                c.plate(ref, bad)
