import unittest

import numpy as np
from numpy.testing import assert_array_equal as same

from scripts.marks.contact import after, calibrated, fresh, patterns
from tests.marks_examples import paid, patches, surfaces


class MeasuredContact(unittest.TestCase):
    def setUp(self):
        self.grids, self.points, self.hits, self.bits, self.caps = patches()
        self.r = paid()

    def test_literal_surfaces(self):
        t, u = calibrated(self.bits, self.r)
        self.assertEqual(t.dtype, np.uint8)
        self.assertEqual(u.dtype, np.uint8)
        for i, h in np.ndindex(5, 8):
            first, final = surfaces(self.hits[i, h // 4], self.points[i], h)
            same(t[i, h], first)
            same(u[i, h], final)
        # Permission count before mandatory stopping, including three probes.
        cap = np.repeat(self.caps[:, np.arange(8) // 4], 16, axis=2)
        y = np.take_along_axis(
            t[:, :, :, 10:],
            np.broadcast_to(np.arange(112)[None, None, :, None] // 16, (5, 8, 112, 1)),
            axis=3,
        )[..., 0]
        ok = y <= cap
        pairs = (ok[:, :, :, None] & (u[..., 2] <= cap[:, :, None, :])).sum(
            axis=(1, 2, 3)
        )
        probes = 6 * ok.sum(axis=(1, 2)) + 8 * 9
        same(pairs + probes, [11072, 11072, 13156, 16372, 14896])

    def test_two_coupled_minima_one_consulted(self):
        t, u = calibrated(self.bits, self.r)
        h, sw, n = 34, 50, 23  # H3, sweep3, N8
        delta = np.flatnonzero(t[3, 6, h] != t[3, 6, sw])
        same(delta, [11, 13])
        same(u[3, 6, [h, sw], 55, 2], [5, 6])
        altered = t.copy()
        altered[3, 6, h, 11] = 2
        isolated = after(self.bits, altered, self.r)[0]
        same(isolated[3, 6, h, [n, 55], 2], [6, 5])
        same(u[3, 6, [h, sw], n, 2], [5, 6])
        self.assertEqual(self.caps[3, 1, 1], 5)
        self.r[6, 2, 7] = 5
        alt_t, alt_u = calibrated(self.bits, self.r)
        same(alt_t, t)
        same(alt_u[3, 6, [h, sw], n, 2], [5, 5])
        self.assertEqual(u[2, 0, 36, 81].tolist(), [0, 0, 2, 5])
        # Plus. Keep endpoint and minimum independent.
        same(u[3, [0, 4], 20, 81, 3], [2, 5])
        same(u[3, [0, 4], 52, 81, 3], [5, 5])
        same(
            after(self.bits, t, paid(), forget_minimum=True)[0][3, 6, [h, sw], n, 2],
            [5, 5],
        )
        no_end = after(self.bits, t, paid(), forget_endpoint=True)[0]
        same(no_end[3, [0, 4], 52, 81, 3], [2, 2])
        same(no_end[..., :3], u[..., :3])

    def test_a_neural_prediction_can_be_off_table(self):
        t = fresh(self.bits, self.r)
        t[0, 2, 13, 16] = 11
        u, holes = after(self.bits, t, self.r)
        self.assertEqual(holes.sum(), 16)
        same(u[0, 2, 13, 96:], 255)
        translated = self.r.copy()
        translated[2, 11, :] = [11] * 12 + [12, 13, 13, 14]
        extrapolated, missing = after(self.bits, t, self.r, translated)
        same(holes, missing)
        same(u[~holes], extrapolated[~holes])
        same(extrapolated[0, 2, 13, 96:, 2], translated[2, 11])
        with self.assertRaises(ValueError):
            after(self.bits, t, self.r, self.r)
        self.r[0, 2, 7] = 255
        with self.assertRaises(ValueError):
            calibrated(self.bits, self.r)

    def test_packing_order_and_domains(self):
        six = patterns(self.bits)
        for i, r, f, g in np.ndindex(5, 2, 7, 7):
            a, b = self.bits[i, r, [f, g]]
            bits = [*a[:2], *b[:2], a[3 + g], a[10 + g]]
            self.assertEqual(
                six[i, r, f, g], sum(int(v) << (5 - j) for j, v in enumerate(bits))
            )
        for data in (
            self.bits[0],
            self.bits.astype(float),
            self.bits * 2,
            self.bits[:0],
        ):
            with self.assertRaises(ValueError):
                fresh(data, self.r)
        self.r[1, 0, 0] = 255
        with self.assertRaises(ValueError):
            fresh(self.bits, self.r)
