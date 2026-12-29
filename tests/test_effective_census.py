"""Independent enumeration of complete physical equivalence classes."""

import itertools
import tempfile
import unittest
from pathlib import Path

import numpy as np

from scripts.advance.data import Fold, Goals
from scripts.advance.footprints import END, HIT
from scripts.effective import census as c
from scripts.effective.drawings import Kind, audit, effective, groups
from scripts.workbench.protocol import BASE, EXE, GOALS, build, edit, run
from tests.test_effective_lab import batch, expected, extended


def brute_force(g):
    # Recalculate the entire cap table for every legal edit without using
    # either the one-site threshold or a list of essential minimizers.
    lo, u = g.T
    dwell = HIT[END[:, 0] == END[:, 1]].reshape(-1, 225)
    discs = np.array(
        [np.pad(q, (0, 13 - len(q)), mode="edge") for q in map(np.flatnonzero, dwell)]
    )
    original = u[discs].min(axis=1)

    def accept(q):
        q = np.array(q, dtype=int).reshape(-1, 4)
        match = set()
        for start in range(0, len(q), 192):
            t = q[start : start + 192]
            v = np.zeros((len(t), 256), np.uint8)
            v[:, :225] = u
            v[np.arange(len(t))[:, None], t[:, ::2]] = t[:, 1::2]
            ok = (v[:, discs].min(axis=2) == original).all(axis=1)
            match.update(map(tuple, t[ok].tolist()))
        return match

    single = accept(
        [(i, v, 255, 0) for i in range(225) for v in range(lo[i], 17) if v != u[i]]
    )
    pairs = [(i, j) for i, j in itertools.combinations(range(225), 2) if lo[i] == lo[j]]
    swap = accept([(i, u[j], j, u[i]) for i, j in pairs if u[j] != u[i]])
    active = []
    for i, j in pairs:
        h = int(max(u[i], u[j]))
        if u[i] and u[j] and h <= 14:
            active.append((i, h + 1, j, h + 2))

    def flip(row):
        i, v, j, w = row
        return i, w, j, v

    reverse = accept(list(map(flip, active)))
    around = {(q, flip(q)) for q in accept(active) if flip(q) in reverse}
    corners = {
        ((0, v, 200, w), (0, w, 200, v))
        for v, w in itertools.combinations(range(1, 17), 2)
    }
    return single, swap, corners, around


class AllDrawings(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        build()
        import subprocess

        tmp = tempfile.TemporaryDirectory()
        cls.addClassCleanup(tmp.cleanup)
        subprocess.run([EXE, "bands", Path(tmp.name) / "grids"], check=True)
        cls.g = Goals(tmp.name)

    def test_exact_groups(self):
        for b in [3922, 4517, 4881]:
            g = self.g.bands([b])[0]
            self.assertEqual(bytes(effective(g)), expected(g))
            sets = [set() for _ in range(4)]
            for block in groups(g):
                d = sets[block.kind.rule - 1]
                for row in block.slots:
                    q = tuple(map(tuple, row.tolist()))
                    if len(q) == 1:
                        q = q[0]
                    self.assertNotIn(q, d)
                    d.add(q)
            for x, y in zip(sets, brute_force(g), strict=True):
                self.assertEqual(len(x), len(y))
                self.assertTrue(x == y)
            if b == 3922:
                self.assertIn((137, 3, 163, 4), sets[1])
                self.assertNotIn((163, 4, 255, 0), sets[0])

    def test_joint_minimum_and_preserved_lower(self):
        g = np.zeros((225, 2), np.uint8)
        g[[87, 111, 112, 113, 137], 1] = 2
        g[[87, 137], 1] = 1
        g[112, 0] = 2
        e = effective(g)
        self.assertEqual(e[112], 1)
        edits = groups(g)
        self.assertFalse(
            any(
                (s[:, 0] == 87).all() and (s[:, 2] == 137).all()
                for q in edits
                if q.kind.rule == 4
                for s in q.slots
            )
        )
        for i in [87, 137]:
            self.assertTrue(
                any(
                    [i, 3, 255, 0] in q.slots[:, 0].tolist()
                    for q in edits
                    if q.kind.rule == 1
                )
            )

    def test_original_folds(self):
        report = audit(self.g)
        # jobs, reduced maps, tightened sites, impossible jobs, distinct maps
        np.testing.assert_array_equal(
            report[Fold.FIT, :6], [1, 1532, 1341, 5544, 48, 1532]
        )
        np.testing.assert_array_equal(
            report[Fold.COMPARE, :6], [3, 1152, 816, 1920, 0, 1152]
        )
        np.testing.assert_array_equal(report[Fold.UNIFORM, :6], [5, 24, 0, 0, 0, 24])
        self.assertEqual(report[:, 5].sum(), 4815)

    def test_outside_ordinary_cohort(self):
        changed = self.g.bands([3922])[0]
        changed[1, 1] = 2
        with self.assertRaisesRegex(ValueError, "uncovered"):
            groups(changed)

    def test_pair_crossing_two_requests(self):
        from unittest.mock import patch

        grid = self.g.bands([3922])[0]
        base = np.zeros(329, np.uint8)
        seen = []

        def predict(_exe, ids, edits):
            start = len(seen)
            seen.extend(edits.tolist())
            block = np.zeros((len(ids), 329), np.uint8)
            for i, code in [(3527, 6), (3528, 5)]:
                if start <= i < len(seen):
                    block[i - start, 0] = code
            return block

        with patch.object(c, "_predict", predict):
            out = c.evaluate(3922, grid, base, EXE)
        self.assertEqual(seen[3527], [seen[3528][j] for j in (0, 3, 2, 1)])
        r = out[(out[:, 2] == 1) & (out[:, 4] == 6)]
        self.assertEqual(len(r), 1)
        self.assertEqual(r[0, 4:].tolist(), [6, 5, 1, *seen[3527], *seen[3528]])

    def test_population(self):
        count = np.zeros(len(Kind) + 1, np.int64)
        available = count.copy()
        backwards = 0
        for g in self.g.bands(self.g.jobs(Fold.COMPARE)[1]):
            for row in groups(g):
                kind = row.kind
                n = len(row.slots)
                self.assertGreater(n, 0)
                count[kind] += n
                available[kind] += 1
                if kind == Kind.EXCHANGE:
                    backwards += (row.slots[:, 0, 1] < row.slots[:, 0, 3]).sum()
        self.assertEqual(backwards, 1624)
        np.testing.assert_array_equal(
            count[1:],
            [
                221184,
                2976768,
                134784,
                0,
                254616,
                1752,
                21960,
                360,
                5800,
                138240,
                89856,
                427648,
                594368,
                2184,
            ],
        )
        self.assertEqual(available[Kind.EXCHANGE], 449)
        np.testing.assert_array_equal(available[-2:], [1008, 984])
        self.assertEqual(sum(count[k] * k.orientations for k in Kind), 6121816)

    def test_message_results_and_guardrails(self):
        jobs = (edit(4517), edit(4517, (116, 1)), edit(4517, (0, 4), (200, 1)))
        request = extended(batch(*jobs))
        response = run(request)
        block = c.decode(request, response)
        base = block[0]
        self.assertEqual(block.shape, (3, 329))
        np.testing.assert_array_equal(c.checked(block, base), [[0, 6], [0, 2], [1, 6]])
        for i in [0, 1, 7, 10, len(request) - 1]:
            bad = bytearray(response)
            bad[i] ^= 1
            with self.assertRaises(ValueError):
                c.decode(request, bytes(bad))
        for bad in [response[:-1], response + b"x"]:
            with self.assertRaises(ValueError):
                c.decode(request, bad)
        for column in [0, 1, 52, 54, 102, 104, 328]:
            z = block.copy()
            z[2, column] = 3 if column < 2 else z[2, column] ^ 1
            with self.assertRaises(ValueError):
                c.checked(z, base)

    def test_preserve_edit_pairing_and_sign(self):
        result = c.baseline(self.g, EXE, BASE)
        self.assertEqual(result.shape, (len(GOALS), 329))
        out = c.evaluate(4517, self.g.bands([4517])[0], result[4517 - 3921], EXE)

        def row(kind, pred, k, x, y):
            a = out[np.all(out[:, :6] == [4517, kind, pred, k, x, y], axis=1)]
            self.assertEqual(len(a), 1)
            return list(a[0, 6:])

        self.assertEqual(
            row(Kind.PROTECTED, 2, 6, 2, 255), [16, 116, 1, 255, 0, 255, 0, 255, 0]
        )
        corner = row(Kind.CORNERS, 1, 0, 0, 1)
        self.assertGreater(corner[0], 0)
        self.assertEqual(corner[1:5], [0, 1, 200, 4])
        self.assertEqual(corner[5:], [0, 4, 200, 1])
        self.assertGreater(row(Kind.WORK, 1, 0, 0, 1)[0], 0)
        self.assertEqual(out.dtype, np.int64)
        self.assertEqual(len(np.unique(out[:, :6], axis=0)), len(out))
