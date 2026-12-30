"""Fresh physical evaluation of the existing development and five hand drawings."""

import os
import shutil
import struct
import subprocess
import tempfile
import unittest
from pathlib import Path

import numpy as np

from scripts.advance.data import MASKS, Goals, check_effort, check_trials, table
from tests.marks_examples import patches


def paths():
    centers = [(x, y) for y in range(2, 7) for x in range(2, 23)]
    return [
        (x, y, u, v)
        for x, y in centers
        for u, v in centers
        if 0 <= u - x <= 4 and 0 <= v - y <= 4 and (x == u or y == v)
    ]


@unittest.skipUnless(shutil.which("cargo"), "requires Rust")
class Observer(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        temp = tempfile.TemporaryDirectory()
        cls.addClassCleanup(temp.cleanup)
        cls.root = Path(temp.name)
        cls.exe = (
            Path(os.environ.get("CARGO_TARGET_DIR", "target")) / "release/cam-advance"
        )
        subprocess.run(
            ["cargo", "build", "--release", "--bin", "cam-advance"], check=True
        )
        cls.env = {**os.environ, "CAM_THREADS": "1"}
        cls.old = cls.root / "development"
        subprocess.run([cls.exe, "bands", cls.root / "grids"], env=cls.env, check=True)
        subprocess.run(
            [cls.exe, "bank", "development", cls.old], env=cls.env, check=True
        )
        cls.grid = patches()[0]

    def test_existing_plans_and_observations(self):
        ids = np.unique(table(self.old / "b.tsv", 13)[:, 0])
        grids = Goals(self.root).bands(ids)
        raw = b"".join(
            struct.pack("<I", i) + g.tobytes() for i, g in zip(ids, grids, strict=True)
        )
        keep = {
            "b.tsv": None,
            "a.tsv": b"",
            "open.tsv": b"",
            "tracks.tsv": b"4",
            "effort.tsv": b"2",
        }
        for threads in (1, 3):
            output = self.root / str(threads)
            run = subprocess.run(
                [self.exe, "drawn", output],
                input=raw,
                env={**self.env, "CAM_THREADS": str(threads)},
                check=True,
                capture_output=True,
            )
            self.assertEqual(run.stdout, b"")
            self.assertEqual({p.name for p in output.iterdir()}, set(keep))
            for name, kind in keep.items():
                header, *rows = (self.old / name).read_bytes().splitlines(keepends=True)
                expected = header + b"".join(
                    r for r in rows if kind is None or r.split(b"\t")[1] == kind
                )
                self.assertEqual((output / name).read_bytes(), expected)

    def test_hand_drawings(self):
        from scripts.marks.observer import solve

        ids = np.arange(9001, 9006, dtype=">u4")
        out = self.root / "examples"
        solve(ids, self.grid, out, threads=2)
        plans = table(out / "b.tsv", 13)
        t = table(out / "tracks.tsv", 18)
        e = table(out / "effort.tsv", 9)
        self.assertEqual(t.shape, (5 * 49, 18))
        np.testing.assert_array_equal(plans[:, 0], np.repeat(ids, 21))
        np.testing.assert_array_equal(plans[:, 1], np.tile(MASKS, 5))
        np.testing.assert_array_equal(e[:, [0, 2]], plans[:, :2])
        np.testing.assert_array_equal(e[:, 1], 2)
        check_effort(np.empty((0, 9), int), e)
        check_trials(plans, t, False)
        d = plans[:, 7].reshape(5, 21)
        mixed = ((MASKS & 15) > 0) & ((MASKS & 240) > 0)
        np.testing.assert_array_equal(d[0], 1)
        np.testing.assert_array_equal(d[1], ~mixed)
        np.testing.assert_array_equal(
            d[2], (~mixed).astype(int) + np.isin(MASKS, [6, 12])
        )
        np.testing.assert_array_equal(d[3], d[2] + mixed)
        np.testing.assert_array_equal(d[4], d[2])
        self.assertTrue((t[:, 13] > t[:, 12]).any())
        # A separate pointwise replay of every issued ticket, including retained endpoints.
        ends = paths()
        p = np.arange(225)
        for row in t:
            i, h = row[0] - 9001, row[3] - 1
            lower, upper = self.grid[i].astype(int).T
            z = np.zeros(225, int)
            for slot in range(row[4]):
                cmd, y, mask = row[5 + 3 * slot : 8 + 3 * slot]
                self.assertTrue(mask & (1 << h))
                if cmd <= 225:
                    sample = cmd - 1
                else:
                    depth, path = divmod(cmd - 226, 685)
                    x, a, u, b = ends[path]
                    sample = 25 * b + u
                    dx = p % 25 - np.clip(p % 25, x, u)
                    dy = p // 25 - np.clip(p // 25, a, b)
                    area = dx**2 + dy**2 <= (1 + h // 4) ** 2
                    m = z[area].min()
                    q = m + (3 - (h // 2) % 2) * max(0, depth + 1 - m - h % 2) // 3
                    self.assertLessEqual(q, upper[area].min())
                    z[area] = np.maximum(z[area], q)
                self.assertEqual(y, z[sample])
            self.assertEqual(row[14], np.maximum(lower - z, 0).sum())
            self.assertEqual(row[16], np.maximum(z - lower, 0).sum())
            self.assertFalse((z > upper).any())

    def test_grid_wins_over_known_id_and_preserves_impossible_demand(self):
        from scripts.marks.observer import solve

        # No disc with a legal center can touch the corner. Neither goal
        # number nor a high unused ceiling can repair the requirement.
        ids = [901, 2**32 - 1]
        grid = np.zeros((2, 225, 2), np.uint8)
        grid[:, 0, :] = 1
        grid[:, 1, 1] = 16
        output = self.root / "corners"
        solve(ids, grid, output)
        plans = table(output / "b.tsv", 13)
        np.testing.assert_array_equal(plans[:, 0], np.repeat(ids, 21))
        np.testing.assert_array_equal(plans[:, 2:9], 0)
        np.testing.assert_array_equal(
            plans[:, 9], [int(m).bit_count() for m in plans[:, 1]]
        )
        np.testing.assert_array_equal(plans[:, 10:], 0)
        before = (output / "b.tsv").read_bytes()
        with self.assertRaises((FileExistsError, subprocess.CalledProcessError)):
            solve([9001], self.grid[:1], output)
        self.assertEqual((output / "b.tsv").read_bytes(), before)

    def test_adapter_checks_before_converting(self):
        from scripts.marks.observer import solve

        path = self.root / "invalid"
        g = self.grid[:2]
        for ids, grid, workers in (
            ([], g[:0], 1),
            ([0], g[:1], 1),
            ([-1], g[:1], 1),
            ([2**32 + 1], g[:1], 1),
            ([901.5], g[:1], 1),
            ([901, 901], g, 1),
            ([902, 901], g, 1),
            ([901], g, 1),
            ([901, 902], g.astype(int), 1),
            ([901, 902], g[:, :, 0], 1),
            ([901, 902], g, 0),
            ([901, 902], g, 257),
            ([901, 902], g, 1.5),
        ):
            with self.subTest(ids=ids, shape=grid.shape, threads=workers):
                with self.assertRaises(ValueError):
                    solve(ids, grid, path, threads=workers)
                self.assertFalse(path.exists())

    def test_invalid_last_record_never_creates_directory(self):
        dest = self.root / "empty" / "rejected"
        good = struct.pack("<I", 9001) + self.grid[0].tobytes()
        second = struct.pack("<I", 9002) + self.grid[1].tobytes()
        over_limit = (
            b"".join(struct.pack("<I", 2**31 + i) + good[4:] for i in range(20_000))
            + b"x"
        )
        for raw, workers, reason in (
            (b"", 1, b"no drawings"),
            (good[:-1], 1, b"incomplete drawing"),
            (good + b"\x00", 1, b"incomplete drawing"),
            (good * 2, 1, b"drawing ID"),
            (second + good, 1, b"drawing ID"),
            (bytes(4) + good[4:], 1, b"drawing ID"),
            (good + second[:-2] + bytes([1, 0]), 1, b"drawing bands"),
            (good + second[:-1] + bytes([17]), 1, b"drawing bands"),
            (good + second[:4] + bytes(450), 1, b"drawing bands"),
            (over_limit, 1, b"too many drawings"),
            (good, 0, b"CAM_THREADS"),
            (good, 257, b"CAM_THREADS"),
        ):
            with self.subTest(length=len(raw), threads=workers):
                result = subprocess.run(
                    [self.exe, "drawn", dest],
                    input=raw,
                    env={**self.env, "CAM_THREADS": str(workers)},
                    check=False,
                    capture_output=True,
                )
                self.assertNotEqual(result.returncode, 0)
                self.assertIn(reason, result.stderr)
                self.assertFalse(dest.parent.exists())
