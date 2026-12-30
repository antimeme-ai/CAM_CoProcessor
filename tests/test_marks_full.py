"""Independent physical scores, witnesses, and the changed-sensor canary."""

import os
import subprocess
import tempfile
import unittest
from pathlib import Path

import numpy as np
from numpy.testing import assert_array_equal as same

from scripts.advance.data import MASKS, Goals, table
from scripts.marks.search import full, named
from tests.marks_examples import paid, patches


class FullContact(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        if not Path(os.getenv("CAM_MARKS", "target/release/cam-marks")).exists():
            raise unittest.SkipTest("cargo build --release --bin cam-marks")
        cls.grid = patches()[0]
        cls.r = paid()

    def test_change_one_saturated_measurement(self):
        g = np.full((1, 225, 2), [0, 16], np.uint8)
        g[0, 104, 0] = 14
        i = np.flatnonzero(MASKS == 4)[0]
        self.assertEqual(full(g, self.r).count[0, i], 1)
        altered = self.r.copy()
        altered[2, 10, 15] = 13
        self.assertEqual(full(g, altered).count[0, i], 0)
        altered[2, 10, 15] = 255
        with self.assertRaises(ValueError):
            full(g, altered)

    def test_hand_scores_and_named_contact(self):
        answer = full(self.grid, self.r, threads=3)
        same(answer.count.sum(axis=1), [21, 12, 14, 23, 14])
        same(answer.effort[2:, 0], [53, 61, 79])
        # Body 7 on Plus, H vs sweep at 3 followed by N at 8.
        from scripts.advance.shape import END

        def code(a, b, d):
            return (
                226 + (d - 1) * 685 + np.flatnonzero((END == [a, b]).all(axis=1)).item()
            )

        pairs = np.array([[code(i, 114, 3), code(89, 89, 8)] for i in [114, 89]])
        grid = np.repeat(self.grid[3:4], 2, 0)
        a = named(grid, self.r, pairs)[:, 6]
        same(a[:, [2, 3, 5, 6, 7]], [[2, 1, 5, 0, 5], [2, 0, 6, 2, 6]])
        altered = self.r.copy()
        altered[6, 2, 7] = 5
        b = named(grid, altered, pairs)[:, 6]
        same(b[:, [2, 3, 5, 6, 7]], [[2, 1, 5, 0, 5], [2, 1, 5, 2, 5]])
        same(full(self.grid, self.r).rows, answer.rows)
        with self.assertRaises(ValueError):
            named(grid, self.r, np.zeros_like(pairs))
        with self.assertRaises(ValueError):
            full(np.zeros_like(grid), self.r)

    def test_against_rust_observer(self):
        with tempfile.TemporaryDirectory() as d:
            base = Path(d)
            if "CAM_ADVANCE" in os.environ:
                base = Path(os.environ["CAM_ADVANCE"])
            elif Path("target/release/cam-advance").exists():
                for commands in [["bands", "grids"], ["bank", "development"]]:
                    subprocess.run(
                        [
                            "target/release/cam-advance",
                            *commands[:-1],
                            base / commands[-1],
                        ],
                        capture_output=True,
                        check=True,
                    )
            else:
                self.skipTest("build cam-advance or set CAM_ADVANCE")
            goals = Goals(base)
            b = table(base / "development/b.tsv", 13).reshape(-1, 21, 13)
            grids = goals.bands(b[:, 0, 0])
            p = full(grids, self.r)
            same(p.count, b[:, :, 7])
            same(p.effort.sum(axis=0), [374, 138, 611, 16940])
            # Two histories on a three-marker job. One would damage stock.
            q = named(
                goals.bands(np.repeat(4332, 4)),
                self.r,
                np.array([[2545, 4737], [2682, 4737], [2545, 2683], [2682, 2683]]),
            )
            same(q[:2, [2, 3, 6, 7], 2], 2)
            same(q[:2, [2, 3, 6, 7], 6], [[0] * 4, [2] * 4])
            same(q[:2, [2, 3, 6, 7], 7], [[4] * 4, [5, 4, 5, 4]])
            same(q[:2, [2, 3, 6, 7], 3], [[1] * 4, [0, 1, 0, 1]])
            same(q[2:, [1, 5], 4], [[1, 1], [0, 1]])
            same(q[2:, [1, 5], 5], 3)
            # Verify all 441 actual B trials, including probe, stop, no second cut.
            rows = table(base / "development/tracks.tsv", 18)
            rows = rows[rows[:, 1] == 4]
            self.assertEqual(len(rows), 441)
            asked = rows[:, [5, 8]].copy()
            asked[asked[:, 0] == 0, 0] = 226  # ignored when the physical trial stopped
            result = named(goals.bands(rows[:, 0]), self.r, asked)[
                np.arange(441), rows[:, 3] - 1
            ]
            acted = rows[:, 4] >= 1
            same(result[acted, 0], 1)
            same(result[acted, 2], rows[acted, 6])
            continued = rows[:, 4] == 2
            same(result[continued, 3], 1)
            same(result[continued, 5], rows[continued, 9])
            same(result[acted, 4], rows[acted, 13])
            same(rows[~acted, 13], 0)
            # Execute the retained witnesses under each actual first reading.
            self._witnesses(p, grids)

    def _witnesses(self, p, grids):
        indices = []
        jobs = []
        actions = []
        for i, k in np.ndindex(len(grids), 21):
            if p.first[i, k] == 0:
                self.assertEqual(p.count[i, k], 0)
                continue
            for h in range(8):
                if int(MASKS[k]) >> h & 1:
                    indices.append((i, k, h))
                    jobs.append(i)
                    actions.append([p.first[i, k], p.next[i, k, h]])
        records = named(grids[jobs], self.r, np.array(actions))
        groups = {}
        for (i, k, h), r, a in zip(indices, records, actions):
            yes, done, y, allowed, passed, reply, _, _ = r[h]
            self.assertTrue(yes and allowed)
            groups.setdefault((i, k, y), []).append((a[1], done, reply, passed))
        counts = np.zeros(p.count.shape, int)
        for (i, k, y), leaves in groups.items():
            action, done, replies, passed = map(np.array, zip(*leaves))
            self.assertEqual(len(set(action)), 1)
            if done.all():
                same(action, 0)
            for s in np.unique(replies):
                at = replies == s
                if passed[at].all():
                    counts[i, k] += at.sum()
        same(counts, p.count)
