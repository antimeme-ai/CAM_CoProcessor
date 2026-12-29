"""Independent geometry and information checks on both pieces and all plans."""

import os
import shutil
import subprocess
import tempfile
import unittest
from concurrent.futures import ThreadPoolExecutor
from functools import lru_cache
from pathlib import Path

import numpy as np

from scripts import pairs
from scripts.advance.data import Bank, Fold, Goals
from scripts.advance.prices import Rows
from scripts.workbench.protocol import (
    BASE,
    CODES,
    EXE,
    SUPPORTS,
    Experiment,
    build,
    pair,
    run,
)


@lru_cache(maxsize=96)
def case(a, b, *edits):
    raw = pair(a, b, *edits)
    return Experiment.read(raw, run(raw))


@unittest.skipUnless(shutil.which("cargo"), "needs Rust")
class Paid(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        build()
        cls.ends, _ = pairs.layout(
            subprocess.check_output([EXE.with_name("cam-life"), "layout"])
        )
        tmp = tempfile.TemporaryDirectory()
        cls.addClassCleanup(tmp.cleanup)
        cls.root = Path(tmp.name)
        subprocess.run([EXE, "bands", cls.root / "grids"], check=True)
        cls.goals = Goals(cls.root)
        cls.saved = np.loadtxt(BASE / "replay/trials.tsv", dtype=int, skiprows=1)
        # The release includes six extra development pairs outside the lab.
        roles = cls.goals.meta(cls.saved[:, 0])[:, 1]
        offered = np.isin(roles, [Fold.COMPARE, Fold.LOWERED])
        cls.development = np.unique(cls.saved[~offered, :2], axis=0).tolist()
        cls.saved = cls.saved[offered]
        cls.originals = [
            tuple(map(int, v)) for v in np.unique(cls.saved[:, :2], axis=0)
        ]

    def test_pair_validation(self):
        raw = pair(3921, 4517)
        self.assertEqual(case(3921, 4517).forecast.student, 0)
        self.assertEqual((len(self.development), len(self.originals)), (6, 22))
        for bad in (
            *(pair(a, b) for a, b in self.development),
            raw[:-1],
            raw + b"\0",
            raw[:5] + b"\x02" + raw[6:],
            pair(7000, 4517),
            pair(7097, 4517),
            pair(4120, 4517),
            pair(3921, 6025),
            pair(3921, 4517, (70, 1)),
        ):
            proc = subprocess.run(
                [EXE, "lab"], input=bad, capture_output=True, check=False
            )
            self.assertEqual((proc.returncode, proc.stdout), (1, b""))

    def check_trial(self, grid, body, t):
        self.assertIn(t.declared, (0, 1))
        self.assertLessEqual(len(t.steps), 2)
        z = np.zeros(225, dtype=np.int32)
        for s in t.steps:
            z, y = pairs.advance(self.ends, z, body - 1, s.code)
            self.assertEqual(s.reading, y)
            self.assertEqual(s.surface, z.astype("u1").tobytes())
            self.assertTrue(np.all(z <= grid[:, 1]))
            if s.code <= 225:
                self.assertEqual(
                    (s.start, s.end, s.depth, s.touch), (s.code - 1, s.code - 1, 0, b"")
                )
            else:
                d, i = divmod(s.code - 226, 685)
                a, b = map(int, self.ends[i])
                self.assertEqual((s.start, s.end, s.depth), (a, b, d + 1))
                cells = []
                for j in range(225):
                    dx = max(0, a % 25 - j % 25, j % 25 - b % 25)
                    dy = max(0, a // 25 - j // 25, j // 25 - b // 25)
                    if dx * dx + dy * dy <= (1 + int(body > 4)) ** 2:
                        cells.append(j)
                self.assertEqual(s.touch, bytes(cells))
        left = int(np.maximum(grid[:, 0] - z, 0).sum())
        optional = int(np.maximum(z - grid[:, 0], 0).sum())
        self.assertEqual((t.remaining, t.optional, t.lost), (left, optional, 0))
        self.assertFalse(left and t.declared)

    def check_tree(self, grid, tree):
        prior = sum(1 << (body - 1) for body in tree.trials)
        answers = {}
        paths = {}
        complete = {}
        branches = {}
        for body, t in tree.trials.items():
            self.check_trial(grid, body, t)
            prefix = ()
            bit = 1 << (body - 1)
            for s in t.steps:
                self.assertEqual(paths.setdefault(prefix, s.code), s.code)
                prefix += ((s.code, s.reading),)
                answers[prefix] = answers.get(prefix, 0) | bit
                surface = np.frombuffer(s.surface, dtype=np.uint8)
                complete[prefix] = complete.get(prefix, True) and np.all(
                    surface >= grid[:, 0]
                )
            self.assertEqual(paths.setdefault(prefix, 0), 0)
        for prefix, finished in complete.items():
            if finished:
                self.assertEqual(
                    paths[prefix], 0, "paid again after certain completion"
                )
        self.assertEqual(tree.first, paths[()])
        for t in tree.trials.values():
            mask = prior
            prefix = ()
            for s in t.steps:
                prefix += ((s.code, s.reading),)
                mask = answers[prefix]
                self.assertEqual(s.mask, mask)
                if len(prefix) == 1:
                    branches[s.reading] = (s.reading, mask, paths[prefix])
            self.assertEqual(
                (t.mask, t.declared), (mask, int(complete.get(prefix, False)))
            )
        self.assertEqual(tree.branches, tuple(sorted(branches.values())))

    def test_literal_physics_every_pixel_and_history(self):
        for a, b, *edits in [
            (3921, 4517),
            (3921, 4518),
            (3921, 3921),
            (3929, 4113),
            (4753, 4517),
            (4699, 6002),
            (4331, 3957),
            (7001, 4517),
            (7096, 6024),
            (3921, 4114, (116, 16), (118, 0)),
            (3921, 4457, (111, 8)),
            (4109, 4517, (70, 2)),
            (3921, 4113, (137, 0), (138, 0)),
            (3921, 3921, (137, 0), (138, 0)),
            (4305, 4517, (120, 0)),
            (3921, 4517, (9, 12), (85, 5)),
            (3921, 4517, (195, 2)),
        ]:
            with self.subTest(a=a, b=b, edits=edits):
                pair_result = case(a, b, *edits)
                ga, gb = self.goals.bands([a, b]).copy()
                self.assertEqual(pair_result.original, gb[:, 1].tobytes())
                for i, u in edits:
                    gb[i, 1] = u
                self.assertEqual(
                    (pair_result.a, pair_result.b), (ga.tobytes(), gb.tobytes())
                )
                for grid, trees in ((ga, pair_result.before), (gb, pair_result.after)):
                    for tree in trees.values():
                        self.check_tree(grid, tree)
                if pair_result.forecast.parts > 1:
                    self.assertEqual(
                        pair_result.forecast.declarations,
                        tuple(
                            sum(t.declared for t in v.trials.values())
                            for v in pair_result.after.values()
                        ),
                    )
                self.assertEqual(
                    max(map(pair_result.total, CODES)), pair_result.total(8)
                )

    def test_interventions(self):
        for b in (4517, 4113):
            old, new = case(3921, b), case(3921, b + 1)
            self.assertEqual(old.before[1], new.before[1])
            self.assertEqual([x.score(0) for x in (old, new)], [(0, 8), (0, 8)])
            self.assertEqual([x.score(1) for x in (old, new)], [(1, 6), (1, 8)])
        for k, last, first, end, y, second, remaining in (
            (4517, 6, 1922, 6, 2, 2689, 2),
            (4518, 6, 2607, 4, 2, 3374, 0),
        ):
            a, b = case(3921, k).joined(1, 3)
            self.assertEqual(
                (
                    a.mask,
                    b.steps[0].code,
                    b.steps[0].mask,
                    b.steps[0].reading,
                    b.steps[1].code,
                    b.remaining,
                ),
                (last, first, end, y, second, remaining),
            )
        at = case(4753, 4517)
        self.assertEqual(at.before[0], at.before[1])
        self.assertEqual(at.joined(0, 2)[1].track(2)[8:14], (34, 0, 0, 2, 0, 32))
        self.assertEqual(at.joined(0, 6)[1].track(6)[8:14], (34, 0, 1, 0, 0, 80))
        self.assertEqual(case(7001, 4517).total(0), 6)
        self.assertEqual(case(4699, 6002).before[8].first, 2004)
        self.assertEqual(case(4699, 6002).score(8), (8, 0))

    def test_privileged_tiebreaks(self):
        for a, b, first in [(3929, 4113, 2004), (3925, 3921, 1947), (4395, 4081, 5421)]:
            self.assertEqual(case(a, b).before[8].first, first)
        self.assertEqual(
            case(3929, 4113).before[8].commands(), (2004, 3374, 2689, 0, 0)
        )

    def test_inert_edits_and_moving_messages(self):
        base = case(3921, 4517)
        bridge = case(3921, 4517, (116, 1))
        x = case(3921, 4517, (0, 1), (200, 4))
        y = case(3921, 4517, (0, 4), (200, 1))
        for edited in (bridge, x, y):
            self.assertNotEqual(base.b, edited.b)
            self.assertEqual(edited.after, base.after)
            self.assertEqual(edited.before, base.before)
        self.assertEqual([p.total(p.forecast.student) for p in (x, y)], [8, 7])
        self.assertEqual([p.total(p.forecast.hybrid) for p in (base, bridge)], [8, 7])

    def test_relaxed_ceiling(self):
        improved = False
        for a, b, i, low, high in [
            (3921, 4517, 195, 0, 2),
            (3921, 4517, 120, 0, 2),
            (4699, 6002, 13, 0, 16),
            (4753, 4518, 120, 1, 7),
            (7001, 4517, 79, 0, 7),
            (4305, 4113, 112, 0, 16),
        ]:
            v = int(self.goals.bands([b])[0, i, 1])
            lo, hi = [case(a, b, *([(i, u)] if u != v else [])) for u in (low, high)]
            for k in CODES:
                self.assertLessEqual(lo.total(k), hi.total(k))
                improved |= lo.total(k) < hi.total(k)
            for m in SUPPORTS:
                old = sum(t.declared for t in lo.after[m].trials.values())
                self.assertLessEqual(
                    old, sum(t.declared for t in hi.after[m].trials.values())
                )
        self.assertTrue(improved)

    def test_original_trials(self):
        with ThreadPoolExecutor(max_workers=4) as pool:
            list(pool.map(lambda ab: case(*ab), self.originals))
        for a, b, k, goal, kind, entry, body, *values in self.saved.tolist():
            result = case(a, b)
            self.assertEqual(result.forecast.student, k)
            x, y = result.joined(k, body)
            if kind == 0:
                self.assertEqual((a, result.before[k].partition()), (goal, entry))
            else:
                self.assertEqual((kind, b, x.mask), (4, goal, entry))
            self.assertEqual((x if kind == 0 else y).track(body), (body, *values))

    @unittest.skipUnless("CAM_ADVANCE" in os.environ, "requires original simulation")
    def test_all_plans_and_tracks_in_example_pairs(self):
        root = Path(os.environ["CAM_ADVANCE"])
        goals = Goals(root)
        ordinary = Bank(root, goals, Fold.COMPARE)
        lowered = Bank(root, goals, Fold.LOWERED)
        uniform = Bank(root, goals, Fold.UNIFORM)
        price = np.frombuffer(
            (BASE / "311.bin").read_bytes(), dtype="<u4", offset=44, count=8 * 13
        ).reshape(8, 13)
        threads = int(os.environ.get("CAM_LAB_THREADS", "0"))
        queries = list(self.originals)
        if threads:
            # One pair for every B, cycling through all single-patch As.
            aa = np.r_[ordinary.menu.ids, lowered.menu.ids].tolist()
            bb = np.r_[ordinary.b_ids, uniform.b_ids].tolist()
            queries.extend((aa[i % len(aa)], b) for i, b in enumerate(bb))
            queries = list(dict.fromkeys(queries))

        def check(jobs):
            a, b = jobs
            x, y = (
                (lowered if a >= 7001 else ordinary),
                (uniform if b >= 6001 else ordinary),
            )
            p = case(a, b)
            ai = int(np.searchsorted(x.menu.ids, a))
            bi = int(np.searchsorted(y.b_ids, b))
            offers = Rows(np.r_[price[:, 0], 1], np.vstack([price[:, 1:], y.loss[bi]]))
            selections = x.menu.subset(np.array([a])).select(offers)[0]
            for k, tree in p.before.items():
                r = x.menu.entry[ai, selections[k]]
                self.assertEqual(tree.commands(), tuple(x.menu.a[r, 3:8]))
                for h, t in tree.trials.items():
                    self.assertEqual(t.track(h), tuple(x.at[r, h - 1, 3:]))
            for j, tree in enumerate(p.after.values()):
                self.assertEqual(tree.commands(), tuple(y.b[bi, j, 2:7]))
            self.assertEqual(
                [
                    t.track(h)
                    for tree in p.after.values()
                    for h, t in tree.trials.items()
                ],
                list(map(tuple, y.bt[bi, :, 3:])),
            )

        with ThreadPoolExecutor(max_workers=threads or 4) as pool:
            list(pool.map(check, queries))
