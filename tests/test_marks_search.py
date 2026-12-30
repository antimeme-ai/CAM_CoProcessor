"""Literal readings and two-level declaration tests for the forecast search."""

import os
import subprocess
import unittest
from pathlib import Path

import numpy as np
from numpy.testing import assert_array_equal as same

from scripts.advance.data import MASKS
from scripts.marks.contact import calibrated
from scripts.marks.search import menu
from tests.marks_examples import paid, patches


def exhaustive(t, u, caps, demand, support):
    """Enumerate choices per observed group using arrays of raw member answers."""
    available = np.array([h for h in range(8) if support >> h & 1])
    bound = np.column_stack(
        (np.repeat(caps[np.arange(8) // 4], 16, axis=1), np.zeros((8, 3), np.uint8))
    )
    first = np.zeros((8, 115, 4), np.uint8)
    first[:, :112, :2] = t[:, :, :2]
    for i in range(112):
        first[:, i, 2:] = t[:, i, [10 + i // 16, 3 + i // 16]]
    best = [0] * 10
    for i in range(115):
        if (first[available, i, 2] > bound[available, i]).any():
            continue
        row = [0, i + 1] + [0] * 8
        readings = first[available, i, 3]
        for y in np.unique(readings):
            branch = available[readings == y]
            if (first[branch, i, :2] >= demand).all():
                row[0] += len(branch)
                continue
            if i >= 112:
                last = first[branch].copy()
            else:
                last = np.zeros((len(branch), 115, 4), np.uint8)
                last[:, :112] = u[branch, i]
                last[:, 112:, :2] = t[branch, i, None, :2]
                last[:, 112:, 3] = t[branch, i, :3]
            ok = (last[:, :, 2] <= bound[branch]).all(axis=0)
            end = last[:, :, 3]
            good = (last[:, :, :2] >= demand).all(axis=2)
            receives = end[:, None, :] == end[None, :, :]
            count = (good[None, :, :] | ~receives).all(axis=1).sum(axis=0)
            count[~ok] = 0
            j = count.argmax()
            if count[j]:
                row[0] += int(count[j])
                for h in branch:
                    row[2 + h] = int(j) + 1
        if row[0] > best[0]:
            best = row
    return best


class ForecastSearch(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        if not Path(os.getenv("CAM_MARKS", "target/release/cam-marks")).exists():
            raise unittest.SkipTest("cargo build --release --bin cam-marks")
        _, _, _, bits, cls.caps = patches()
        cls.needs = np.tile(np.array([5, 2], np.uint8), (5, 1))
        cls.t, cls.u = calibrated(bits, paid())

    def test_exact_counts_and_single_record(self):
        plan = menu(self.t, self.u, self.caps, self.needs)
        same(plan.count.sum(axis=1), [21, 12, 14, 23, 14])
        same(
            plan.count[2],
            np.isin(MASKS, [1, 2, 4, 8, 16, 32, 64, 128, 96, 192]).astype(int)
            + 2 * np.isin(MASKS, [6, 12]),
        )
        # One altered endpoint, one missed marker, both missed markers.
        shifted = np.repeat(self.u[2:3], 3, 0)
        shifted[0, 0, 36, 81, 3] = 2
        shifted[1, 0, 36, 81, 1] = 2
        shifted[2, 0, 36, 81, :2] = [5, 2]
        adjust = menu(
            self.t[2:], shifted, np.repeat(self.caps[2:3], 3, 0), self.needs[2:]
        )
        same(
            adjust.count,
            plan.count[2] + np.array([1, 0, 2])[:, None] * np.isin(MASKS, [17, 255]),
        )
        for i, k in ((2, 0), (2, 20), (3, 7), (4, 5)):
            same(
                plan.rows[i, k],
                exhaustive(
                    self.t[i], self.u[i], self.caps[i], self.needs[i], int(MASKS[k])
                ),
            )

    def test_workers_and_arbitrary_contradictions(self):
        rng = np.random.default_rng(551)
        t = rng.integers(0, 5, self.t[:2].shape, dtype=np.uint8)
        u = rng.integers(0, 5, self.u[:2].shape, dtype=np.uint8)
        u[:, 0, :, ::4] = 255
        caps = np.full((3, 2, 7), 3, np.uint8)
        needs = np.tile(np.array([4, 3], np.uint8), (3, 1))
        index = np.array([1, 0, 0])
        a = menu(t, u, caps, needs, index, missing=True)
        b = menu(t, u, caps, needs, index, threads=2, missing=True)
        same(a.rows, b.rows)
        same(a.rows[1], a.rows[2])
        for i, k in ((0, 20), (1, 20), (0, 15), (1, 18), (1, 4)):
            j = index[i]
            same(a.rows[i, k], exhaustive(t[j], u[j], caps[i], needs[i], int(MASKS[k])))

    def test_internal_groups_are_unrestricted(self):
        t = np.zeros_like(self.t[:1])
        u = np.zeros_like(self.u[:1])
        # Only the very first query can finish anyone. The first pair
        # disagrees about pass at its second reply. Six other prefixes
        # accept their distinct continuations despite identical last replies.
        t[0, :, 0, 3] = [1, 1, 2, 3, 4, 5, 6, 7]
        for h in range(8):
            u[0, h, 0, h, :2] = [5, 2]
        caps = np.zeros_like(self.caps[:1])
        result = menu(t, u, caps, self.needs[:1])
        same(result.rows[0, -1], [6, 1, 0, 0, 3, 4, 5, 6, 7, 8])
        # Permission follows T's floor rather than the endpoint.
        t[0, 1, 0, 10] = 1
        same(menu(t, u, caps, self.needs[:1]).rows[0, -1], 0)
        t[0, 1, 0, 10] = 0
        # Differing final replies now certify one member of mask 3.
        u[0, 0, 0, 0, 3] = 1
        same(
            menu(t, u, caps, self.needs[:1]).rows[0, -1], [7, 1, 1, 1, 3, 4, 5, 6, 7, 8]
        )
        same(menu(t, u, caps, self.needs[:1], central=True).count[:, -1], 0)

    def test_stop_and_probe(self):
        t = np.zeros_like(self.t[:1])
        u = np.zeros_like(self.u[:1])
        t[0, 0, 0, :3] = [5, 2, 5]
        t[0, 1:, 0, 2] = 0
        p = menu(t, u, self.caps[:1], self.needs[:1])
        same(p.rows[0, 0], [1, 1, 0, 0, 0, 0, 0, 0, 0, 0])
        same(p.rows[0, -1], [1, 1] + [113] * 8)
        # A paid zero can separate the two. A blank probe cannot.
        t[0, 0, 0, 3] = 1
        same(menu(t, u, self.caps[:1], self.needs[:1]).rows[0, -1], [1, 1] + [0] * 8)

    def test_unavailable_records_require_explicit_partial_search(self):
        u = self.u[3:4].copy()
        u[0, 0, 20, 81] = 255
        data = self.t[3:4], u, self.caps[3:4], self.needs[3:4]
        with self.assertRaises(ValueError):
            menu(*data)
        same(menu(*data, missing=True).rows[0, 7], 0)
        u[0, 0, 20, 81, 3] = 2
        with self.assertRaises(ValueError):
            menu(*data, missing=True)

    def test_refuse_malformed_inputs(self):
        for changed in (self.u[:, 0], self.u.astype(float), self.u[:1]):
            with self.assertRaises(ValueError):
                menu(self.t, changed, self.caps, self.needs)
        for k in (-1, 5, 65536):
            with self.assertRaises(ValueError):
                menu(self.t, self.u, self.caps, self.needs, np.full(5, k))
        bad = self.u[:1].copy()
        bad[0, 0, 0, 0, 0] = 255
        with self.assertRaises(ValueError):
            menu(self.t[:1], bad, self.caps[:1], self.needs[:1])
        for raw in (b"", bytes([1, 0, 0, 0]) * 3):
            run = subprocess.run(
                [os.getenv("CAM_MARKS", "target/release/cam-marks")],
                input=raw,
                capture_output=True,
                check=False,
            )
            self.assertNotEqual(run.returncode, 0)
            self.assertEqual(run.stdout, b"")
