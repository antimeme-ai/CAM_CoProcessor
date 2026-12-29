"""Both predictor views and the underlying physical experiment."""

import shutil
import subprocess
import tempfile
import unittest
from pathlib import Path

import numpy as np

from scripts.advance.data import Goals
from scripts.workbench.protocol import (
    BASE,
    EXE,
    GOALS,
    Forecast,
    Reader,
    batch,
    build,
    edit,
    pair,
    run,
)


def extended(raw):
    return raw[:4] + bytes([raw[4] + 2]) + raw[5:]


def both(raw):
    q = extended(raw)
    stream = Reader(q, run(q))
    old = run(raw)
    for i in range(int.from_bytes(raw[5:7], "little")):
        a = len(raw) + i * 52
        assert stream.raw[stream.i : stream.i + 52] == old[a : a + 52]
        yield Forecast.read(stream), Forecast.read(stream), stream.get("225s")[0]
    if raw[4] == 2:
        yield stream.get("225s")[0]
        assert stream.raw[stream.i :] == old[len(raw) + 52 :]
    else:
        stream.end()


def expected(grid):
    # Direct union of discs that fit at each height.
    y, x = np.indices((9, 25)).reshape(2, 225)
    d = np.array(
        [
            (np.abs(x - i) + np.abs(y - j) <= r)
            for r in (1, 2)
            for i in range(2, 23)
            for j in range(2, 7)
        ]
    )
    out = np.zeros(225, np.uint8)
    for h in range(1, 17):
        out[d[~d[:, grid[:, 1] < h].any(axis=1)].any(axis=0)] = h
    return bytes(out)


@unittest.skipUnless(shutil.which("cargo"), "needs Rust")
class EffectiveForecast(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        build()
        tmp = tempfile.TemporaryDirectory()
        cls.addClassCleanup(tmp.cleanup)
        subprocess.run([EXE, "bands", Path(tmp.name) / "grids"], check=True)
        cls.g = Goals(tmp.name)

    def test_batch_and_integer_projection(self):
        full = batch(*map(edit, GOALS))
        self.assertEqual(len(run(extended(full))), 393967)
        results = list(both(full))
        self.assertEqual(len(results), 1176)
        weights = (
            np.frombuffer(
                (BASE / "geometry.bin").read_bytes(), dtype="<u2", offset=12, count=104
            )
            .reshape(8, 13)
            .astype(np.int64)
        )
        self.assertFalse(weights[3].any())
        for job, (raw, c, e) in zip(GOALS, results, strict=True):
            self.assertEqual(raw, c, job)
            self.assertEqual(len(e), 225)
            scores = weights[:, 0] * c.n - weights[:, 1:] @ c.sums
            if job == 3929:
                self.assertEqual(tuple(scores[[2, 4]]), (13482, 13482))
                self.assertEqual(c.hybrid, 2)
            if job == 3921:
                self.assertEqual(scores[4], -15827)
            scores[3] = np.iinfo(np.int64).min
            self.assertEqual(np.argmax(scores), c.hybrid)

    def test_corners_contact_bridge_and_joint_effect(self):
        j = 4517
        jobs = [
            edit(j),
            edit(j, (9, 12), (85, 5)),
            edit(j, (0, 4), (200, 1)),
            edit(j, (88, 5), (95, 6)),
            edit(j, (88, 6), (95, 5)),
            edit(j, (116, 1)),
            edit(j, (140, 1)),
            edit(j, (116, 1), (140, 1)),
            edit(j, (120, 0)),
            edit(j, (120, 3)),
            edit(j, (123, 2)),
            edit(3922, (137, 3), (163, 4)),
        ]
        rows = list(both(batch(*jobs)))
        self.assertEqual(
            rows[::-1] + [rows[1]], list(both(batch(*jobs[::-1], jobs[1])))
        )
        for job, (_, _, e) in zip(jobs, rows, strict=True):
            grid = self.g.bands([int.from_bytes(job[:2], "little")])[0]
            for i, v in zip(job[2::2], job[3::2]):
                if i < 225:
                    grid[i, 1] = v
            self.assertEqual(e, expected(grid))
        self.assertTrue(all(x[1:] == rows[0][1:] for x in rows[:7]))
        self.assertEqual([x[0].student for x in rows[:5]], [0, 0, 1, 0, 1])
        self.assertEqual((rows[5][0].hybrid, rows[5][1].hybrid), (2, 6))
        self.assertNotEqual(rows[7][2], rows[0][2])
        self.assertEqual(rows[7][1].hybrid, 2)
        self.assertEqual(rows[8][2][170], 0)
        self.assertEqual(rows[8][1].declarations, (0,) * 21)
        self.assertEqual(rows[9][2][170], 3)
        self.assertEqual(rows[0][2][170], 2)
        self.assertEqual(rows[10][1].student, 1)

    def test_demand_exceeds_best_dwell(self):
        for b, edits, topology in [
            (4665, [(0, 11), (137, 0)], (2, 3)),
            (4113, [(137, 0), (145, 0)], (2, 4)),
            (3921, [(36, 0), (87, 0)], (1, 2)),
        ]:
            (raw, c, e), original = both(pair(3921, b, *edits))
            self.assertEqual((raw.parts, c.parts), topology)
            self.assertEqual(c.declarations, (0,) * 21)
            self.assertEqual(raw.declarations, ((255 if raw.parts == 1 else 0),) * 21)
            if b == 4665:
                self.assertEqual(
                    (raw.student, c.student, e[162], original[162]), (5, 2, 0, 14)
                )

    def test_pair_keeps_real_drawing_and_all_paid_traces(self):
        for b, edits in [
            (4517, [(116, 1)]),
            (4517, [(120, 0)]),
            (4517, [(120, 3), (170, 2)]),
            (4517, [(88, 6), (95, 5)]),
            (4457, [(111, 8)]),
            (4113, [(137, 0), (138, 0)]),
            (6001, []),
        ]:
            pair_rows, original = both(pair(3921, b, *edits))
            self.assertEqual([pair_rows], list(both(batch(edit(b, *edits)))))
            self.assertEqual(original, expected(self.g.bands([b])[0]))
            if edits == [(116, 1)]:
                self.assertEqual(pair_rows[0].declarations, (255,) * 21)
                self.assertNotEqual(pair_rows[1].declarations, (255,) * 21)

    def test_no_partial_output(self):
        valid = batch(edit(4517))
        for case in (
            pair(4517, 4517),
            pair(3921, 7001),
            pair(3921, 4517)[:-1],
            valid + b"x",
            batch(edit(4517), edit(4517, (116, 1), (116, 2))),
            batch(edit(4517, (70, 1))),
            batch(),
            batch(*[edit(4517)] * 1177),
        ):
            p = subprocess.run(
                [EXE, "lab"], input=extended(case), capture_output=True, check=False
            )
            self.assertEqual((p.returncode, p.stdout), (1, b""))
            self.assertTrue(p.stderr)
            self.assertNotIn(b"panic", p.stderr)
