"""Act with one shared tree, opening or message. These are different restrictions."""

import os
import shutil
import subprocess
import tempfile
import unittest
from pathlib import Path

import numpy as np

from scripts.advance.data import Bank, Fold, Goals
from scripts.advance.decisions import (
    First,
    Pairs,
    Second,
    can_share,
    clique,
    conflicts,
    decomposition,
    edge_scores,
    edges,
    multiplicities,
    novelty,
    optima,
    strict,
    transfer,
)
from scripts.advance.prices import Rows


class Decisions(unittest.TestCase):
    def test_strict_tree_shared_opening(self):
        # The same first command can split into either continuation.
        r = np.array([[1, 1, 0], [1, 1, 0]])
        h = np.array([[0, 1, 0], [1, 0, 0], [0, 0, 0]])
        x = np.array([0, 0, 1])
        y = np.array([1, 2, 2])
        trial = lambda a: [
            (np.array([[1, 1, 0]]) if a == 0 else np.array([[1, -1, 0], [-1, 1, 0]]))
        ]
        out = strict(r, h, x, y, lambda i: trial(i)[0])
        self.assertEqual(out.tree.tolist(), [[1, 0, 0]] * 2)
        self.assertEqual(out.opening.tolist(), [[0, 0, 0], [1, 0, 0]])
        score, mask = optima(r, h)
        self.assertEqual(mask.tolist(), [[1, 2, 3]] * 2)
        self.assertEqual(score.tolist(), [[1] * 3] * 2)
        self.assertTrue(can_share(mask[:, [0, 2]]))
        bad = conflicts(mask, mask)
        self.assertEqual(bad.tolist(), [[-1, 0, -1], [0, -1, -1], [-1] * 3])
        self.assertEqual(len(clique(bad)), 2)
        # Pairwise intersection can still leave an empty three-way intersection.
        game = np.array([[3, 5, 6]], np.int64)
        self.assertTrue(np.all(conflicts(game, game) == -1))
        self.assertFalse(can_share(game))
        nine = np.array([1 << np.arange(9)])
        self.assertEqual(len(clique(conflicts(nine, nine))), 9)

    def test_common_codes_and_signed_shift(self):
        # Two As like different codes, so grading each A separately would give 18.
        v = np.array([[[9, 8], [8, 8]], [[7, 9], [8, 8]]])
        self.assertEqual(v[:, 0].sum(axis=0).max(), 17)
        fit = np.array([[5, 5], [6, 2]])
        actual = np.array([[16, 17], [16, 18]])
        result = transfer(fit, actual)
        self.assertEqual(result.best.tolist(), [1, 1])
        self.assertEqual(result.first.tolist(), [0, 0])
        self.assertEqual(result.shared.tolist(), [1, 0])
        delta = decomposition(actual, result, np.array([1, 1]))
        self.assertEqual(delta.tolist(), [[0, 1, -1], [2, 0, -2]])
        self.assertFalse(delta.sum(axis=1).any())
        edge = edge_scores(
            np.array([[9, 8], [8, 8]]), np.array([0]), np.array([1]), np.array([0, 1])
        )
        self.assertEqual(edge.advantage.tolist(), [1])
        self.assertEqual(edge.deficit.tolist(), [0])
        self.assertEqual(edge.over_shared.tolist(), [0])
        lose = edge_scores(
            np.array([[9, 8], [8, 9]]), np.array([0]), np.array([1]), np.array([1, 0])
        )
        self.assertEqual(lose.advantage.tolist(), [-2])
        self.assertEqual(lose.deficit.tolist(), [1])
        self.assertEqual(lose.over_shared.tolist(), [-1])

    def test_novelty_and_unavailability(self):
        old_r = np.array([[0, 0, -1], [0, 1, -1]])
        old_h = np.array([[2, 2, 9], [2, 0, 5]])
        r = np.array([[0, 0, -1], [0, 1, -1], [1, 0, -1], [0, 3, -1]])
        h = np.array([[2, 2, 9], [4, 2, 0], [0, 1, 0], [0, 3, 7]])
        novel = novelty(r, h, old_r, old_h)
        self.assertEqual(novel.new_a.tolist(), [False, False, True, True])
        self.assertEqual(novel.new_h.tolist(), [False, True, True, True])
        self.assertEqual(novel.new_contrast.tolist(), [False, False, True, True])
        self.assertEqual(novel.excluded.tolist(), [False, False, False, True])
        # Every old price has an A with a strict conflict against h[3].
        self.assertTrue((novel.witness[3] >= 0).all())
        v, mask = optima(np.array([[-1, 0, 0]]), np.array([[0, 8, 7]]))
        self.assertEqual(mask[0, 0], 4)
        self.assertEqual(v[0, 0], -7)

    def test_invalid_assignments(self):
        missing = np.iinfo(np.int64).min
        x = np.array([[9, 8, missing], [7, 8, missing]], dtype=np.int64)
        y = np.array([[9, 8, missing], [missing, 8, 7]], dtype=np.int64)
        ref = transfer(x, x)
        for codes in (np.array([-2, 0]), np.array([2, 0]), np.array([1])):
            with self.subTest(codes=codes), self.assertRaises(ValueError):
                decomposition(x, ref, codes)
        with self.assertRaises(ValueError):
            edge_scores(y, np.array([0]), np.array([1]), np.array([0, 2]))
        with self.assertRaises(ValueError):
            transfer(x, y)
        with self.assertRaises(ValueError):
            edge_scores(x, np.array([0]), np.array([1]), np.array([-2, 0]))

    def test_variant_arithmetic(self):
        a, b = edges(8)
        self.assertEqual(
            sorted(zip(a, b)),
            [(0, 1), (0, 2), (1, 3), (2, 3), (4, 5), (4, 6), (5, 7), (6, 7)],
        )
        with self.assertRaises(ValueError):
            edges(5)


@unittest.skipUnless(shutil.which("cargo"), "needs Rust")
class Literal(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        temp = tempfile.TemporaryDirectory()
        cls.addClassCleanup(temp.cleanup)
        root = Path(temp.name)
        cmd = ["cargo", "run", "--quiet", "--release", "--bin", "cam-advance", "--"]
        subprocess.run([*cmd, "bands", root / "grids"], check=True)
        subprocess.run(
            [*cmd, "bank", "development", root / "development"],
            env={**os.environ, "CAM_THREADS": "3"},
            check=True,
        )
        cls.goals = Goals(root)
        cls.dev = Bank(root, cls.goals, Fold.DEVELOPMENT)
        cls.pairs = Pairs(First(cls.dev), Second(cls.dev))

    def test_actual_declarations_costs_surveys_and_both(self):
        p = self.pairs
        first, second = self.dev.at, self.dev.bt
        plans = p.plans(Rows.single(self.dev.loss))
        self.assertEqual(plans.shape, (6, 9))
        r = p.physical(plans)
        np.testing.assert_array_equal(r.total, p.exact)
        for a, b in np.ndindex(plans.shape):
            selected = first[plans[a, b]]
            later = second[b]
            chosen = np.stack(
                [
                    next(row for row in later if (row[2], row[3]) == (x[11], x[3]))
                    for x in selected
                ]
            )
            self.assertEqual(
                r.both[a, b],
                sum(x[12] * y[12] for x, y in zip(selected, chosen, strict=True)),
            )
            self.assertEqual(
                r.known[a, b], sum(int(z[11]).bit_count() == 1 for z in selected)
            )
            for ix, column in enumerate((12, 13, 14, 4, 16, 17)):
                self.assertEqual(r.current[a, b, ix], selected[:, column].sum())
                self.assertEqual(r.later[a, b, ix], chosen[:, column].sum())
        self.assertEqual(r.total[0, 4:8].tolist(), [8, 9, 9, 9])
        self.assertEqual(r.total[-2:, -1].tolist(), [3, 6])
        self.assertEqual(p.physical(p.first.control(3)).total[0, 4:8].tolist(), [8] * 4)
        with self.assertRaises(ValueError):
            p.physical(plans[::-1])

    def test_strictness_and_swap(self):
        p = Pairs(First(self.dev, [901]), Second(self.dev, [2193, 2194, 2195, 2196]))
        move = p.edges()
        self.assertEqual(move.tree.tolist(), [[1, 1, 0, 0]])
        self.assertEqual(move.opening.tolist(), [[1, 1, 0, 0]])
        plans = p.plans(Rows.single(p.second.loss))
        self.assertEqual(p.swapped(plans).tolist(), [[2, 2, 0, 0]])
        self.assertEqual(p.swapped(p.first.control(3)).tolist(), [[0, 0, 0, 0]])
        f = p.first.openings(0)
        self.assertEqual(f.shape, (12, 43))
        np.testing.assert_array_equal(f.max(axis=0), p.first.menu.r[0])

    def test_two_successes_on_either_blank_can_be_different_bodies(self):
        p = Pairs(First(self.dev, [1081]), Second(self.dev, [902]))
        rows = p.first.menu.a
        i = int(np.flatnonzero((rows[:, 1] == 0) & (rows[:, 2] == 4768904))[0])
        outcome = p.physical(np.array([[i]]))
        self.assertEqual(outcome.current[0, 0, 0], 2)
        self.assertEqual(outcome.later[0, 0, 0], 2)
        self.assertEqual(outcome.both[0, 0], 0)

    def test_advantage_without_strict_decision(self):
        p = Pairs(First(self.dev, [970]), Second(self.dev, [2193, 2194, 2195, 2196]))
        plans = p.plans(Rows.single(p.second.loss))
        self.assertEqual(p.first.menu.a[plans[0, :2], 3].tolist(), [4060, 4745])
        self.assertEqual(p.swapped(plans)[0, 0], 2)
        self.assertEqual(p.edges().tree[0, 0], 0)
        self.assertEqual(p.edges().opening[0, 0], 0)

    def test_swaps_keep_the_same_a(self):
        p = Pairs(First(self.dev), Second(self.dev, [2193, 2194, 2195, 2196]))
        plans = p.plans(Rows.single(p.second.loss))
        for bad in (plans[0], plans[::-1], np.full_like(plans, -1)):
            with self.subTest(shape=bad.shape), self.assertRaises(ValueError):
                p.swapped(bad)

    def test_duplicate_geometry(self):
        for f, known in [(Fold.FIT, (744, 1485)), (Fold.TUNE, (192, 378))]:
            for ids, num in zip(self.goals.jobs(f), known, strict=True):
                count = multiplicities(self.goals.bands(ids))
                self.assertEqual(float(np.sum(1 / count)), num)
        self.assertEqual(
            multiplicities(self.goals.bands(np.arange(2193, 2197))).tolist(),
            [1, 2, 2, 1],
        )
