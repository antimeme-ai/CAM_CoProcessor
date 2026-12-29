"""Forecast conformance on the original release, new ties and topology edits."""

import os
import random
import shutil
import subprocess
import tempfile
import unittest
from pathlib import Path

import numpy as np

from scripts.advance.data import Goals, prices
from scripts.advance.footprints import components, disconnected
from scripts.workbench.protocol import (
    BASE,
    EXE,
    GOALS,
    SUPPORTS,
    batch,
    build,
    edit,
    forecasts,
    pair,
)


@unittest.skipUnless(shutil.which("cargo"), "needs Rust")
class Predictions(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        build()
        temporary = tempfile.TemporaryDirectory()
        cls.addClassCleanup(temporary.cleanup)
        cls.root = Path(temporary.name)
        subprocess.run([EXE, "bands", cls.root / "grids"], check=True)
        cls.goals = Goals(cls.root)

    def test_entire_release(self):
        normal = BASE / "ordinary/normal.tsv"
        with normal.open() as stream:
            student = stream.readline().split().index("311")

        def table(path):
            return np.loadtxt(path, skiprows=1, dtype=int)

        codes, geometry, supports = map(
            table, (normal, BASE / "hybrid/hybrid.tsv", BASE / "hybrid/support.tsv")
        )
        for t in (codes, geometry, supports):
            np.testing.assert_array_equal(t[:, 0], GOALS)
        predictions = forecasts(*map(edit, GOALS))
        for b, p, c, r, s in zip(
            GOALS, predictions, codes, geometry, supports, strict=True
        ):
            self.assertEqual(p.student, c[student], b)
            self.assertEqual((p.hybrid, p.n, *p.sums), tuple(r[1:]), b)
            exact = (b - 2001) // 192 % 2 == 1 or b >= 6001
            self.assertEqual(p.parts, 1 + exact, b)
            self.assertEqual(p.distance == 65535, exact, b)
            self.assertEqual(
                p.declarations, tuple(s[1:22]) if exact else (255,) * 21, b
            )
        self.assertEqual(
            (predictions[4457 - 3921].distance, predictions[4457 - 3921].n), (0, 2)
        )

    def test_controls(self):
        (
            x,
            y,
            near,
            bridge,
            tie,
            weighted,
            opened,
            blocked,
            base,
            sliver,
            three,
            witness,
        ) = forecasts(
            edit(4517, (0, 1), (200, 4)),
            edit(4517, (0, 4), (200, 1)),
            edit(4517, (9, 12), (85, 5)),
            edit(4517, (116, 1)),
            edit(4049, (136, 0)),
            edit(4457, (111, 8)),
            edit(4517, (195, 2)),
            edit(4517, (120, 0)),
            edit(3921),
            edit(3921, (137, 0), (138, 0)),
            edit(4113, (137, 0), (138, 0)),
            edit(4517, (79, 0)),
        )
        self.assertEqual((x.student, y.student, near.student), (0, 1, 0))
        self.assertEqual(
            (x.hybrid, y.hybrid, bridge.student, bridge.hybrid), (6, 6, 0, 2)
        )
        self.assertEqual(
            (bridge.parts, bridge.distance, bridge.n, bridge.sums), (1, 4, 9, (0,) * 12)
        )
        self.assertEqual((tie.hybrid, tie.n, tie.distance), (2, 27, 156))
        self.assertEqual((weighted.hybrid, weighted.n, weighted.distance), (7, 4, 114))
        self.assertEqual(weighted.sums, (0, 0, 4, 4, 7, 11, 7, 0, 7, 14, 18, 26))
        self.assertEqual(
            (opened.hybrid, opened.declarations[SUPPORTS.index(17)]), (4, 2)
        )
        self.assertEqual(
            (witness.parts, base.parts, base.declarations), (2, 1, (255,) * 21)
        )
        for p, count in ((sliver, 2), (three, 3), (blocked, 2)):
            self.assertEqual((p.parts, p.distance, p.n, p.hybrid), (count, 65535, 1, 2))
            self.assertEqual(p.declarations, (0,) * 21)
            self.assertEqual(p.sums, (0,) * 12)

    def test_edits_against_python(self):
        rng = random.Random(4809)
        jobs, grids = [], []
        for b in rng.sample(GOALS, 135):
            g = self.goals.bands([b])[0].copy()
            choices = np.flatnonzero(g[:, 0] < 16)
            changes = []
            for i in sorted(rng.sample(choices.tolist(), 2)):
                choices2 = set(range(int(g[i, 0]), 17)) - {int(g[i, 1])}
                value = rng.choice(sorted(choices2))
                g[i, 1] = value
                changes.append((i, value))
            jobs.append(edit(b, *changes))
            grids.append(g)
        predictions = forecasts(*jobs)
        for g, p in zip(grids, predictions, strict=True):
            self.assertEqual(p.parts, len(components(g)))
            if p.parts == 2:
                d = disconnected(g)[0]
                self.assertEqual(p.declarations, tuple(d))
                self.assertEqual(p.sums, tuple(prices(d[None, :])[1][0]))
        expected = subprocess.check_output(
            [EXE, "infer", BASE / "311.bin"], input=np.array(grids).tobytes()
        )
        self.assertEqual(
            [p.student for p in predictions], list(map(int, expected.split()))
        )
        if "CAM_DEPLOY" in os.environ:
            from scripts.advance.forecast import evaluate_hybrid

            geometric, _ = evaluate_hybrid(
                np.array(grids), Path(os.environ["CAM_DEPLOY"])
            )
            self.assertEqual([p.hybrid for p in predictions], geometric.codes.tolist())
            np.testing.assert_array_equal(
                [p.sums for p in predictions], geometric.wide.h
            )

    def test_bad_request_no_partial_results(self):
        b = edit(4517)
        good = batch(b, edit(4517, (70, 2)))
        self.assertEqual(len(forecasts(b, edit(4517, (70, 2)))), 2)
        bad = [
            b"",
            good[:6],
            b"bad!" + good[4:],
            good[:4] + b"\x05" + good[5:],
            good + b"\0",
            batch(),
            batch(*([b] * 1177)),
            batch(b, edit(7001)),
            batch(edit(3920)),
            batch(edit(6025)),
            batch(edit(4517, (225, 1))),
            batch(edit(4517, (0, 0))),
            batch(edit(4517, (70, 1))),
            batch(edit(4517, (0, 17))),
            batch(edit(4517, (240, 0))),
            batch(edit(4517, (255, 1))),
            batch(edit(4517, (1, 1), (0, 1))),
            batch(edit(4517, (255, 0), (0, 2))),
            batch(edit(4517, (0, 1), (0, 2))),
            batch(b, b + b"xx"),
            pair(4517, 4517),
            pair(3921, 7001),
        ]
        for raw in bad + [good[:n] for n in range(7, len(good))]:
            result = subprocess.run(
                [EXE, "lab"], input=raw, capture_output=True, check=False
            )
            self.assertEqual(result.returncode, 1, raw[:30])
            self.assertEqual(result.stdout, b"")
            self.assertTrue(result.stderr)
            self.assertNotIn(b"panic", result.stderr)

    @unittest.skipUnless("CAM_DEPLOY" in os.environ, "requires fitting deployment")
    def test_repack(self):
        from scripts.workbench.geometry import pack

        self.assertEqual(
            pack(Path(os.environ["CAM_DEPLOY"]) / "prices.npz"),
            (BASE / "geometry.bin").read_bytes(),
        )
