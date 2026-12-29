"""Direct evaluation of complete plans and the earlier seven messages."""

import os
import shutil
import subprocess
import tempfile
import unittest
from pathlib import Path

import numpy as np

from scripts.advance.data import (
    CHARGE,
    MASKS,
    MAX_COST,
    PARTS,
    Bank,
    Fold,
    Goals,
    Menu,
    prices,
)
from scripts.advance.footprints import (
    END,
    disconnected,
    features,
    rule,
)
from scripts.advance.prices import (
    PUBLISHED,
    Projection,
    Rows,
    dictionary,
    fit,
    neighbors,
    refit,
    rounded,
    targets,
)


def blocks(p):
    groups = {}
    for i in range(8):
        owner = int(p) >> (3 * i) & 7
        groups[owner] = groups.get(owner, 0) | 1 << i
    return set(groups.values())


def literal(a, h, n):
    def order(row):
        groups = blocks(row[2])
        cost = sum(
            x
            for m, x in zip((6, 12, 17, 34, 68, 102, 136, 192, 196, 204, 238, 255), h)
            if m in groups
        )
        return (cost - n * row[8], -row[9], *row[10:13], *row[3:8])

    return min(a, key=order)


def tiny():
    # Identical primary profiles, opposite secondary order. At a tie in
    # aggregate, the A-specific survey decides against current D on A2.
    return Menu(
        np.array(
            [
                [1, 0, 0, 11, 0, 0, 0, 0, 1, 1, 1, 1, 2, 0],
                [1, 0, 0xFAC688, 31, 0, 0, 0, 0, 0, 0, 1, 1, 2, 0],
                [2, 0, 0, 21, 0, 0, 0, 0, 1, 1, 1, 1, 2, 0],
                [2, 0, 0xFAC688, 41, 0, 0, 0, 0, 0, 2, 1, 1, 2, 0],
            ]
        )
    )


class Numerical(unittest.TestCase):
    def test_allowed(self):
        self.assertEqual(len(PARTS), 43)
        self.assertEqual(PARTS[0], 0)
        self.assertEqual(PARTS[-1], 0xFAC688)
        self.assertNotIn(0xFAC648, PARTS)
        self.assertEqual(MAX_COST.tolist(), [4, 2, 2, 2, 2, 4, 2, 2, 3, 4, 6, 8])
        for p, row in zip(PARTS, CHARGE, strict=True):
            s = blocks(p)
            self.assertTrue(s <= set(MASKS))
            self.assertEqual(6 in s, 96 in s)
            if 12 in s:
                self.assertIn(192, s)
            self.assertEqual(
                row.tolist(),
                [
                    int(x in s)
                    for x in (6, 12, 17, 34, 68, 102, 136, 192, 196, 204, 238, 255)
                ],
            )
        # Equal prices can hide a change on every singleton.
        d = np.array([[0] * 21, [int(m).bit_count() for m in MASKS]])
        k, h = prices(d)
        self.assertEqual(k.tolist(), [0, 8])
        self.assertFalse(np.any(h))
        d[0, -1] = 1
        with self.assertRaises(ValueError):
            prices(d)

    def test_ties_and_fit(self):
        m = tiny()
        l = np.zeros((4, 12), int)
        l[:, -1] = [0, 1, 1, 2]
        r = Rows(np.ones(4, int), l)
        self.assertEqual(m.select(r).tolist(), [[0, 0, 0, 42], [0, 42, 42, 42]])
        proj = Projection(m, r)
        self.assertEqual(
            proj.scores(l).tolist(),
            [[2, 1, 1, 0], [0, 0, 0, 0], [0, 0, 0, 0], [-2, -1, -1, 0]],
        )
        self.assertEqual(proj.select(r).tolist(), [0, 0, 0, 3])
        # Every initial group mean is exactly 1, with unequal denominators.
        group = np.array([0, 1, 1, 0])
        base = refit(l, group)
        self.assertEqual(base.n.tolist(), [2, 2, 0, 0, 0, 0, 0])
        self.assertEqual(base.pooled(l).n.tolist(), [2, 2, 4, 4, 4, 4, 4])
        l2 = np.vstack([l, l[1]])
        f = fit(m, l2, refit(l2, np.append(group, 1)), 2)
        self.assertEqual(f.initial.h[:, -1].tolist(), [2, 0])
        self.assertEqual(f.initial.n.tolist(), [2, 1])
        self.assertEqual(f.best, 2)
        self.assertTrue(all(b.best >= a.best for a, b in zip(f.log, f.log[1:])))
        self.assertTrue(np.all(f.rows.active[f.assign]))
        outer = fit(m, l2, f.rows, 3, f.assign)
        self.assertGreaterEqual(outer.best, f.best)
        with self.assertRaises(ValueError):
            Projection(m, Rows(np.zeros(4, int), np.zeros((4, 12), int)))
        with self.assertRaises(ValueError):
            targets(np.ones((4, 2), int), np.array([True, True]))
        y, rms = targets(proj.scores(l), np.array([True, True, False, True]))
        self.assertAlmostEqual(rms, 1 / (3**0.5))
        self.assertFalse(y[:, 2].any())
        self.assertAlmostEqual(np.sum(y * y), 12)
        self.assertAlmostEqual(abs(y.sum(axis=1)).max(), 0)

    def test_only_one_new_slot_while_keeping_dead_codes(self):
        menu = tiny()
        loss = np.zeros((3, 12), int)
        loss[:, -1] = [0, 1, 2]
        incumbent = np.zeros(3, int)
        start = refit(loss, incumbent, limit=2)
        nested = fit(menu, loss, start, 3, incumbent)
        self.assertEqual(nested.initial.n.tolist(), [3, 0, 1])
        self.assertFalse(nested.rows.active[1])

    def test_wide_sums_for_tied_neighbors(self):
        x = np.zeros((256, 1), np.uint8)
        f = neighbors(x, np.ones((256, 12), np.uint8), x[:1])
        self.assertEqual(f.n[0], 256)
        self.assertEqual(f.h[0, 0], 256)

    def test_neighbors_and_fixed_point(self):
        l = np.zeros((3, 12), int)
        l[:, 0] = [0, 4, 1]
        x = np.array([[0], [2], [255]], np.uint8)
        f = neighbors(x, l, np.array([[1], [0], [254], [255]], np.uint8))
        self.assertEqual(f.n.tolist(), [2, 1, 1, 1])
        self.assertEqual(f.h[:, 0].tolist(), [4, 0, 1, 1])
        h = np.zeros((2, 12))
        h[0, :4] = [-1, 2, 0.25 / 1024, 0.75 / 1024]
        self.assertEqual(rounded(h).h[0, :4].tolist(), [0, 2048, 0, 2])
        self.assertEqual(rounded(h).n.tolist(), [1024, 1024])


@unittest.skipUnless(shutil.which("cargo"), "needs Rust")
class Development(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        temp = tempfile.TemporaryDirectory()
        cls.addClassCleanup(temp.cleanup)
        cls.root = Path(temp.name)
        cmd = ["cargo", "run", "--quiet", "--release", "--bin", "cam-advance", "--"]
        subprocess.run([*cmd, "bands", cls.root / "grids"], check=True)
        subprocess.run(
            [*cmd, "bank", "development", cls.root / "development"],
            check=True,
            env={**os.environ, "CAM_THREADS": "3"},
        )
        cls.goals = Goals(cls.root)
        cls.dev = Bank(cls.root, cls.goals, Fold.DEVELOPMENT)

    def test_every_development_choice(self):
        bank = self.dev
        self.assertEqual(
            bank.b_ids.tolist(), [901, 902, 912, 1102, 2193, 2194, 2195, 2196, 8003]
        )
        m = bank.menu
        r = Rows(np.ones(10, int), np.vstack([bank.loss, MAX_COST]))
        choices = m.select(r)
        for i, goal in enumerate(m.ids):
            candidates = m.a[(m.a[:, 0] == goal) & (m.a[:, 1] == 0)]
            for j, h in enumerate(r.h):
                p = literal(candidates, h, 1)
                self.assertEqual(PARTS[choices[i, j]], p[2])
                if j == 9:
                    continue
                totals = {
                    g[2]: g[8]
                    + sum(bank.d[j, list(MASKS).index(s)] for s in blocks(g[2]))
                    for g in candidates
                }
                self.assertEqual(totals[p[2]], max(totals.values()))
                self.assertEqual(
                    totals[p[2]], p[8] + bank.k[j] - CHARGE[choices[i, j]] @ h
                )
        self.assertEqual(bank.loss[-1, 2:4].tolist(), [2, 0])
        self.assertEqual(m.values(bank.loss)[-2:, -1].tolist(), [1, 4])
        self.assertEqual(m.values(bank.loss)[0, 4:8].tolist(), [0, 1, 1, 1])

    def test_paths_features_and_independent_oracle(self):
        self.assertEqual(END.shape, (685, 2))
        self.assertEqual(END[[0, -1]].tolist(), [[52, 52], [172, 172]])
        g = self.goals.bands(self.dev.b_ids)
        x = features(g)
        self.assertEqual(x.shape, (9, 98))
        self.assertEqual(x[4, -2:].tolist(), [6, 6])
        self.assertEqual(rule(g[4:8]).tolist(), [1] * 4)
        self.assertEqual(x[4, :3].tolist(), [2, 2, 0])
        self.assertEqual(x[4, 6:12].tolist(), [6, 6, 0, 0, 0, 0])
        self.assertEqual(x[5, 54:60].tolist(), [6, 6, 0, 6, 6, 0])
        np.testing.assert_array_equal(x[6, :96], np.roll(x[5, :96], 48))
        for j, b in enumerate(g):
            if self.goals.meta([self.dev.b_ids[j]])[0, 3] == 2:
                got, work = disconnected(b)
                self.assertEqual(got.tolist(), self.dev.d[j].tolist())
                self.assertGreater(work[0], 0)
            else:
                with self.assertRaises(ValueError):
                    disconnected(b)
        for i in (0, 1, 2):
            np.testing.assert_array_equal(features(g[i : i + 1])[0], x[i])
        np.testing.assert_array_equal(rule(g[::-1])[::-1], rule(g))

    def test_reject_incomplete_or_disagreeing_training_files(self):
        for name, edit in [
            ("b", 0),
            ("b", 1),
            ("tracks", 2),
            ("open", 2),
            ("tracks", 3),
            ("open", 3),
            ("tracks", 5),
            ("open", 4),
        ]:
            with (
                self.subTest(table=name, edit=edit),
                tempfile.TemporaryDirectory() as d,
            ):
                folder = shutil.copytree(
                    self.root / "development", Path(d) / "development"
                )
                path = folder / (name + ".tsv")
                rows = path.read_text().splitlines()
                if edit == 2:
                    path.unlink()
                else:
                    if edit < 2:
                        i = next(
                            i for i, s in enumerate(rows) if s.startswith("2193\t6\t")
                        )
                        fields = rows[i].split("\t")
                        fields[7 if edit == 0 else 2] = "0" if edit == 0 else "999999"
                        rows[i] = "\t".join(fields)
                    elif edit == 3:
                        rows.pop()
                    elif edit == 5:
                        j = next(
                            j
                            for j, r in enumerate(rows)
                            if r.startswith("901\t4\t1\t1\t")
                        )
                        fields = rows[j].split("\t")
                        fields[6] = "16"
                        rows[j] = "\t".join(fields)
                    else:
                        rows[4] = rows[3]
                    path.write_text("\n".join(rows) + "\n")
                with self.assertRaises((ValueError, FileNotFoundError)):
                    Bank(d, self.goals, Fold.DEVELOPMENT)

    def test_reject_partial_rows(self):
        raw = self.dev.menu.a
        for wrong in (raw[1:], np.vstack([raw, raw[:1]])):
            with self.assertRaises(ValueError):
                Menu(wrong)
        with self.assertRaises(ValueError):
            self.goals.bands([1999])
        with self.assertRaises(ValueError):
            self.goals.bands([8004])


@unittest.skipUnless(os.getenv("CAM_ADVANCE"), "needs complete fit/tune/earlier banks")
class Prior(unittest.TestCase):
    def test_original_table_and_training(self):
        root = Path(os.environ["CAM_ADVANCE"])
        goals = Goals(root)
        prior = Bank(root, goals, Fold.EARLIER)
        group = rule(goals.bands(prior.b_ids))
        self.assertEqual(
            np.bincount(group[900:]).tolist(), [80, 58, 416, 8, 30, 36, 92]
        )
        old = refit(prior.loss[:900], group[:900])
        np.testing.assert_array_equal(old.n, PUBLISHED.n)
        np.testing.assert_array_equal(old.h, PUBLISHED.h)
        scores = Projection(prior.menu, old).scores(prior.loss)
        self.assertEqual(
            int(
                scores[np.arange(len(group)), group].sum() + len(group) * prior.k.sum()
            ),
            int(prior.menu.values(prior.loss).sum() + len(group) * prior.k.sum()),
        )
        r = prior.menu.subset(np.arange(901, 1621))
        self.assertEqual(
            int(r.values(prior.loss[900:]).sum() + 720 * prior.k[900:].sum()), 3157942
        )
        for fold in (Fold.EARLIER, Fold.FIT, Fold.TUNE):
            b = prior if fold == Fold.EARLIER else Bank(root, goals, fold)
            ix = np.flatnonzero(goals.meta(b.b_ids)[:, 3] == 2)
            for i, band in zip(ix, goals.bands(b.b_ids[ix]), strict=True):
                np.testing.assert_array_equal(disconnected(band)[0], b.d[i])
            if fold == Fold.FIT:
                d = dictionary(b.menu, b.loss, rule(goals.bands(b.b_ids)))
                self.assertGreaterEqual(d.eight.best, d.seven.best)
                self.assertTrue(
                    all(
                        f.log[-1].best == f.best
                        for f in (d.seven, d.nested, d.independent)
                    )
                )
