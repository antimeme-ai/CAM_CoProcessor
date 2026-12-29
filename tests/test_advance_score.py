"""Build a miniature scoring population with no fitted student or future answers."""

import shutil
import subprocess
import tempfile
import unittest
from pathlib import Path

import numpy as np

from scripts.advance.data import Bank, Fold, Goals
from scripts.advance.decisions import First, Novelty, Pairs, Second
from scripts.advance.fit import Bundle
from scripts.advance.forecast import MODELS, WIDER, Forecast, Hybrid
from scripts.advance.prices import PUBLISHED, Projection, Rows
from scripts.advance.score import (
    Population,
    Study,
    equal_parent,
    exercise,
    movement,
    report,
    share_bounds,
    slices,
    tally,
)


@unittest.skipUnless(shutil.which("cargo"), "needs Rust")
class StudyTest(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        temp = tempfile.TemporaryDirectory()
        cls.addClassCleanup(temp.cleanup)
        cls.root = Path(temp.name)
        cmd = ["cargo", "run", "--quiet", "--release", "--bin", "cam-advance", "--"]
        subprocess.run([*cmd, "bands", cls.root / "grids"], check=True)
        subprocess.run(
            [*cmd, "bank", "development", cls.root / "development"], check=True
        )
        g = cls.g = Goals(cls.root)
        b = cls.dev = Bank(cls.root, g, Fold.DEVELOPMENT)
        primary = np.arange(2193, 2197)
        pairs = Pairs(First(b, [901]), Second(b, primary))
        r = pairs.second.loss
        matrix = np.zeros((8, 12), int)
        matrix[0:2] = r[:2]
        book = Rows(np.array([1, 1] + [0] * 6), matrix)
        exercise_rows = Projection(pairs.first.menu, book)
        cls.bundle = Bundle(
            book,
            book,
            PUBLISHED,
            exercise_rows.c,
            exercise_rows.u,
            g.bands(primary),
            r,
            np.zeros((4, 98), int),
            np.zeros(225, bool),
            0,
        )
        code = np.array([0, 1, 1, 1])
        bad = np.array([1, 0, 0, 0])
        methods = {9: np.ones(4, int), 11: code, 12: code}
        methods.update({i: code if i < 300 else bad for i in MODELS})
        full = Rows.single(r)
        raw = {i: full for i in WIDER}
        actual = Forecast(methods, raw)
        hybrid = Hybrid(code, full, b.d[4:8], np.ones((4, 6), int))
        cls.study = Study(pairs, cls.bundle, actual, hybrid)
        cls.data = Population(g, cls.study, 1)
        cls.novel = Novelty(
            np.array([True]),
            np.array([False, True, True, True]),
            np.ones(4, bool),
            np.zeros(4, bool),
            np.full((4, 1), -1),
            np.zeros((1, 43)),
        )

    def test_sums_handoff_and_cost(self):
        study = self.study
        p = study.pairs
        methods = {c.id: c for c in study.policies()}
        self.assertEqual(len(methods), 97)
        self.assertEqual(methods[8].codes.tolist(), [0, 1, 1, 1])
        self.assertEqual(methods[14].codes.tolist(), [0, 1, 1, 1])
        self.assertEqual(p.physical(methods[6].plans).total.tolist(), [[8, 9, 9, 9]])
        self.assertEqual(p.physical(methods[311].plans).total.tolist(), [[7, 8, 8, 8]])
        counted = tally(p, p.physical(methods[311].plans), np.ones(p.shape, bool))
        self.assertEqual(counted.total, 31)
        self.assertEqual(counted.later[0], 30)
        self.assertEqual(counted.current[0], 1)
        self.assertEqual(counted.both, 1)
        self.assertEqual(counted.known, 28)
        self.assertGreater(counted.cost[0], 225 * 8)
        self.assertEqual(
            counted.cost[0],
            sum(
                int(
                    self.dev.effort[
                        (self.dev.effort[:, 0] == i)
                        & (self.dev.effort[:, 1] == 2)
                        & (self.dev.effort[:, 2] == m),
                        3,
                    ].item()
                )
                for i, masks in enumerate(
                    (
                        [1, 6, 6, 8, 16, 96, 96, 128],
                        list(1 << np.arange(8)),
                        list(1 << np.arange(8)),
                        list(1 << np.arange(8)),
                    ),
                    2193,
                )
                for m in masks
            ),
        )
        self.assertTrue(study.actual[:, 2:].max() < 0)
        self.assertEqual(study.actual[:, :2].tolist(), [[8, 7], [8, 9], [8, 9], [8, 9]])
        with self.assertRaises(ValueError):
            exercise(self.g, self.dev, self.dev, self.data, self.study.hybrid)

    def test_parent_and_strict_summaries(self):
        mask = np.zeros((3, 8), bool)
        mask[0, 0] = True
        mask[:, 4:] = True
        v = np.ones_like(mask, int)
        v[:, 4:] = 3
        self.assertEqual(equal_parent(v, mask), (2, 2.0))
        self.assertEqual(equal_parent(v, np.zeros_like(mask)), (0, -1.0))
        groups = slices(self.data)
        self.assertEqual(len(groups), 1)
        metrics = self.study.pairs.edges()
        for policy in self.study.policies():
            if policy.id not in (311, 8):
                continue
            d = self.study.pairs.physical(policy.plans).total
            move = movement(self.study, policy, d, metrics)
            self.assertEqual(
                move.swap.tolist(),
                [[2, 2, 0, 0]] if policy.id == 8 else [[-2, -2, 0, 0]],
            )
            self.assertEqual(
                move.caught.tolist(), [[True] * 4] if policy.id == 8 else [[False] * 4]
            )
            self.assertEqual(
                move.over.tolist(), [1, 1, 0, 0] if policy.id == 8 else [-1, -1, -2, -2]
            )

    def test_order_invariant_parent_score(self):
        use = np.array([[1, 1, 1, 0] * 3], bool)
        a = np.array([[1, 1, 1, 0] * 2 + [1, 0, 0, 0]])
        b = np.array([[1, 0, 0, 0] + [1, 1, 1, 0] * 2])
        self.assertEqual(equal_parent(a, use), equal_parent(b, use))
        self.assertEqual(equal_parent(a, use), (3, 7 / 9))

    def test_certificates_and_report(self):
        w = share_bounds(self.study.pairs)
        self.assertEqual(len(w.nodes), 2)
        self.assertEqual(len(w.witness), 1)
        self.assertEqual(w.witness[0][-1], 901)
        tab = report(self.data, self.novel, self.root / "out")
        self.assertEqual(len(tab), 97)
        with (self.root / "out" / "summary.tsv").open() as f:
            names = f.readline().split()
            rows = [dict(zip(names, x.split(), strict=True)) for x in f]
        r = next(x for x in rows if x["method"] == "311")
        self.assertEqual(int(r["total"]), 31)
        self.assertEqual(int(r["prediction"]), 4)
        self.assertEqual(int(r["joint_parents"]), 1)
        self.assertEqual(float(r["joint_mean"]), 8.0)
        self.assertEqual(int(r["tree_strict"]), 2)
        self.assertEqual(int(r["tree_hits"]), 0)
        self.assertEqual(float(r["assignment"]), -0.5)
        with (self.root / "out" / "parents.tsv").open() as f:
            names = f.readline().split()
            own = [
                dict(zip(names, x.split(), strict=True))
                for x in f
                if x.split()[0] == "311"
            ]
        self.assertEqual(len(own), 1)
        self.assertEqual(int(own[0]["joint_cases"]), 3)
        self.assertEqual(int(own[0]["joint_total"]), 24)
        with self.assertRaises(FileExistsError):
            report(self.data, self.novel, self.root / "out")
