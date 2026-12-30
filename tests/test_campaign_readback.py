"""Run a result-only check without fitted weights, a simulator or a device."""

import os
import unittest
from pathlib import Path

import numpy as np

from scripts.campaign import readback


class Totals(unittest.TestCase):
    def test_paired_contrast_and_time_to_recover_cost(self):
        a, b = readback.Totals, readback.delta
        left = [a(120, 12, 100, 6, -6, 2), a(122, 12, 100, 6, -6, 2)]
        right = [a(110, 12, 100, 6, 0, 2), a(124, 12, 100, 6, 0, 2)]
        ids = np.tile([[0, 0], [0, 1], [1, 1], [1, 0]], (2500, 1))
        z = b(left, right, ids)
        self.assertAlmostEqual(z.advantage, 1 / 3)
        self.assertEqual(z.now, -3)
        self.assertEqual(z.payback, 9)
        self.assertEqual((z.wins, z.ties, z.losses), (1, 0, 1))
        self.assertAlmostEqual(z.low, -1 / 6)
        self.assertAlmostEqual(z.high, 10 / 12)
        self.assertEqual(b(right, left, ids).payback, 0)
        with self.assertRaises(ValueError):
            b(left, right[:1], ids)
        with self.assertRaises(ValueError):
            b(left, [a(110, 6, 100, 3, 0, 2)] * 2, ids)

    @unittest.skipUnless(os.environ.get("CAM_CAMPAIGN_REPORT"), "specify exports")
    def test_report_only(self):
        folder = Path(os.environ["CAM_CAMPAIGN_REPORT"])
        read = readback.Reader.open(folder)
        rows = read.check()
        self.assertEqual(len(rows), 38)
        if read.panel != 1:
            self.assertFalse(read.promotion)
        if read.panel == 0:
            self.assertEqual(sum(r.passes for r in rows), 11)
            for family, expected in [(0, 25080), (1, 37347)]:
                r = read.pair(family, 512, 13, 0, 2211, 2221)
                self.assertEqual(r.payback, expected)
        with self.assertRaises(ValueError):
            read.pair(0, 512, 12, 0, 3010, 1111)
