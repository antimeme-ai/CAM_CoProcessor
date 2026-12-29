"""Verify scoring joins on metadata, development jobs and invented students only."""

import os
import shutil
import subprocess
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch

import numpy as np

from scripts.advance.contrasts import compare, load
from scripts.advance.data import Bank, Fold, Goals
from scripts.advance.decisions import First, Pairs, Second, novelty
from scripts.advance.evaluation import (
    Saved,
    check_dictionary,
    cohorts,
    effort,
    prepare_population,
    scoring,
)
from scripts.advance.fit import Bundle
from scripts.advance.forecast import evaluate, evaluate_hybrid, hybrid, ordinary
from scripts.advance.score import Population, Study, report
from tests.test_advance_forecast import dummy


@unittest.skipUnless(shutil.which("cargo"), "needs Rust")
class EvaluationTest(unittest.TestCase):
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
        cls.g = Goals(cls.root)
        cls.b = Bank(cls.root, cls.g, Fold.DEVELOPMENT)
        cls.deploy = cls.root / "deploy"
        dummy(cls.deploy)
        ordinary(cls.root, cls.deploy, cls.root / "ordinary", development=True)
        hybrid(
            cls.root,
            cls.deploy,
            cls.root / "ordinary",
            cls.root / "hybrid",
            development=True,
        )

    def test_population_boundaries(self):
        c = cohorts(self.g)
        self.assertEqual(list(c), [1, 2, 3, 4, 5])
        self.assertEqual(
            [(len(a), len(b)) for a, b in c.values()],
            [(576, 1152), (96, 1152), (96, 1152), (576, 12), (576, 12)],
        )
        self.assertEqual(
            c[2][0].tolist(), [x for x in c[1][0] if ((x - 2001) % 192) < 32]
        )
        self.assertTrue((c[2][1] == c[3][1]).all())
        self.assertEqual(c[3][0].tolist(), list(range(7001, 7097)))
        self.assertEqual(c[4][1].tolist(), list(range(6001, 6025, 2)))
        self.assertEqual(c[5][1].tolist(), list(range(6002, 6025, 2)))
        info = self.g.info.copy()
        idx = np.flatnonzero(info[:, 0] == 7001)[0]
        info[idx, 9] += 1
        with patch.object(self.g, "info", info), self.assertRaises(ValueError):
            cohorts(self.g)

    def test_legacy_effort(self):
        a, b = list(effort(Fold.DEVELOPMENT, self.b))
        self.assertEqual(a[:5], (6, 1, 6, 6, len(self.b.at) * 8))
        self.assertEqual(b[:5], (6, 2, 9, 189, 9 * 49))
        with (self.root / "development" / "effort.tsv").open() as f:
            next(f)
            rows = [list(map(int, x.split())) for x in f]
        for j in range(6):
            self.assertEqual(a[j + 5], sum(x[j + 3] for x in rows if x[1] == 1))
            self.assertEqual(b[j + 5], sum(x[j + 3] for x in rows if x[1] == 2))

    def test_spoiled_trial_costs(self):
        base = self.root / "spoiled"
        folder = base / "development"
        shutil.copytree(self.root / "development", folder)

        def change(name, i, j, amount):
            file = folder / (name + ".tsv")
            lines = (self.root / "development" / file.name).read_text().splitlines()
            row = lines[i].split()
            row[j] = str(int(row[j]) + amount)
            lines[i] = "\t".join(row)
            file.write_text("\n".join(lines) + "\n")

        for i, j, v in (
            (2, 5, 2**63 - 1 - 36515),
            (2, 3, -334),
            (2, 4, 11076),
            (2, 7, 1),
            (1, 5, -1),
            (1, 4, 1),
            (22, 4, -1),
        ):
            change("effort", i, j, v)
            with self.subTest(i=i, j=j, v=v), self.assertRaises(ValueError):
                Bank(base, self.g, Fold.DEVELOPMENT)
        change("effort", 2, 3, 0)
        for t, plan in ((14, 10), (16, 12)):
            change("tracks", 1, t, 3601)
            change("a", 1, plan, 3601)
            with self.subTest(t=t), self.assertRaises(ValueError):
                Bank(base, self.g, Fold.DEVELOPMENT)

    def test_swapped_diagnostics(self):
        base = self.root / "swapped"
        folder = base / "development"
        shutil.copytree(self.root / "development", folder)
        for file in ("a.tsv", "tracks.tsv"):
            path = folder / file
            header, *rows = path.read_text().splitlines()
            data = [x.split() for x in rows]
            for x in data:
                if x[1] in ("2", "3"):
                    x[1] = str(5 - int(x[1]))
            path.write_text(header + "\n" + "".join("\t".join(x) + "\n" for x in data))
        with self.assertRaises(ValueError):
            Bank(base, self.g, Fold.DEVELOPMENT)

    def test_subsetting_and_seals(self):
        s = Saved.load(self.g, self.deploy, self.root, development=True)
        f, h = s.subset(np.arange(2193, 2197))
        self.assertEqual(f.code(9).tolist(), [1] * 4)
        self.assertEqual(h.d[:, 3].tolist(), [1, 2, 2, 2])
        for method in f.codes:
            np.testing.assert_array_equal(f.code(method), s.forecast.code(method)[4:8])
        for method in f.wide:
            np.testing.assert_array_equal(
                f.wide[method].h, s.forecast.wide[method].h[4:8]
            )
        np.testing.assert_array_equal(h.work, s.hybrid.work[4:8])
        for bad in ([2193, 2193], [2193, 2197], [2194, 2193], []):
            with self.assertRaises(ValueError):
                s.subset(np.array(bad, int))
        changed = self.root / "changed"
        shutil.copytree(self.deploy, changed)
        with (changed / "311.npz").open("ab") as f:
            f.write(b"x")
        with self.assertRaisesRegex(ValueError, "deployment changed"):
            Saved.load(self.g, changed, self.root, development=True)
        with self.assertRaisesRegex(ValueError, "forecast goals"):
            scoring(self.root, self.deploy, self.root, self.root / "wrong")
        self.assertFalse((self.root / "wrong").exists())

    def test_two_runs(self):
        s = Saved.load(self.g, self.deploy, self.root, development=True)
        jobs = np.array([901, 970]), np.arange(2193, 2197)
        with self.assertRaisesRegex(ValueError, "cohort size"):
            prepare_population(self.g, s, 1, self.b, self.b, jobs)
        with patch("scripts.advance.evaluation.exercise") as checked:
            pop = prepare_population(self.g, s, 1, self.b, self.b, jobs)
        checked.assert_called_once()
        p = pop.study.pairs
        current = p.first.menu.r
        costs = p.second.h
        n = novelty(current, costs, current[:1], costs[:1])
        out = self.root / "a"
        copy = self.root / "b"
        report(pop, n, out)
        report(pop, n, copy)
        self.assertGreater(len(list(out.rglob("*.npz"))), 97)
        for file in out.rglob("*"):
            if file.is_file():
                self.assertEqual(
                    file.read_bytes(), (copy / file.relative_to(out)).read_bytes()
                )
        with self.assertRaisesRegex(ValueError, "fitting bands"):
            check_dictionary(s.book, self.g, self.b)

    def test_analysis_on_corrupt_comparison(self):
        from scripts.advance.diagnostics import records
        from scripts.advance.replay import _cases

        s = Saved.load(self.g, self.deploy, self.root, development=True)
        a, b = jobs = np.array([901, 970]), np.arange(2193, 2197)
        with patch("scripts.advance.evaluation.exercise"):
            pop = prepare_population(self.g, s, 1, self.b, self.b, jobs)
        p = pop.study.pairs
        r, h = p.first.menu.r, p.second.h
        out = self.root / "damaged"
        report(pop, novelty(r, h, r[:1], h[:1]), out)
        f, h = s.subset(b)

        def run():
            return list(_cases(out, p, f.code(311), s.book.rows, h.codes, 1))

        def evaluate():
            return list(records(out, 1, a, b, f, h, s.book))

        self.assertTrue(len(run()))
        self.assertEqual(len(evaluate()), 97)

        def damage(path, replacement, call):
            data = path.read_bytes()
            try:
                if replacement is None:
                    path.unlink()
                else:
                    with np.load(path) as items:
                        vals = [v.copy() for v in items.values()]
                    vals[replacement].flat[0] += 1
                    np.savez(path, *vals)
                with (
                    self.subTest(path=path, cell=replacement),
                    self.assertRaises(ValueError),
                ):
                    call()
            finally:
                path.write_bytes(data)

        for file in ("5", "13"):
            damage(out / "pair" / (file + ".npz"), 1, run)
        damage(out / "strict.npz", None, run)
        damage(out / "strict.npz", 0, run)
        damage(out / "pair" / "111.npz", None, evaluate)
        damage(out / "pair" / "111.npz", 2, evaluate)
        damage(out / "pair" / "111.npz", 1, evaluate)
        damage(out / "positions.npz", 0, evaluate)

    @unittest.skipUnless(os.environ.get("CAM_ADVANCE"), "needs fitting examples")
    def test_grouped_comparison(self):
        # Give three fitting families new labels only for the report. Leave
        # their actual work, families, forecasts and eligibility intact.
        base = Path(os.environ["CAM_ADVANCE"])
        g = Goals(base)
        fit = Bank(base, g, Fold.FIT)
        ids = np.array([2001, 2385, 2769])
        b = (ids[:, None] + np.arange(4)).ravel()
        p = Pairs(First(fit, ids), Second(fit, b))
        s = Saved.load(self.g, self.deploy, self.root, development=True)
        forecast = evaluate(g.bands(b), self.deploy)[0]
        hybrid = evaluate_hybrid(g.bands(b), self.deploy)[0]
        pop = Population(g, Study(p, s.book, forecast, hybrid), 1)
        pop.b[:, 2] += 5
        r, h = p.first.menu.r, p.second.h
        n = novelty(r, h, r[:1], h[:1])
        out = self.root / "triples"
        report(pop, n, out)
        compare(out, pop, s.failures)
        with (out / "contrasts.tsv").open() as f:
            names = f.readline().split()
            rows = [dict(zip(names, x.split(), strict=True)) for x in f]
        self.assertEqual(len(rows), 33)
        self.assertEqual([int(r["method"]) for r in rows if int(r["failed"])], [800])
        self.assertIn("4\t800\t-1", (out / "gates.tsv").read_text().splitlines())
        self.assertEqual(
            int(float(next(r["total"] for r in rows if r["method"] == "6"))),
            int(p.exact.sum()),
        )
        for name, field, value in (
            ("groups", "pairs", "243"),
            ("summary", "tree_parents", "851"),
            ("parents", "joint_cases", "19"),
        ):
            path = out / (name + ".tsv")
            source = path.read_text()
            names, *body = source.splitlines()
            row = body[0].split()
            row[names.split().index(field)] = value
            body[0] = "\t".join(row)
            path.write_text("\n".join([names, *body]) + "\n")
            with self.subTest(field=field), self.assertRaises(ValueError):
                load(out, pop)
            path.write_text(source)
        with (out / "parents.tsv").open("a") as f:
            f.write((out / "parents.tsv").read_text().splitlines()[1] + "\n")
        with self.assertRaisesRegex(ValueError, "parent order"):
            compare(out, pop, s.failures)

    @unittest.skipUnless(
        os.environ.get("CAM_ADVANCE") and os.environ.get("CAM_DEPLOY"),
        "needs fitting bank and deployment",
    )
    def test_fitting_projection(self):
        root = Path(os.environ["CAM_ADVANCE"])
        g = Goals(root)
        fit = Bank(root, g, Fold.FIT)
        book = Bundle.load(Path(os.environ["CAM_DEPLOY"]) / "prices.npz")
        check_dictionary(book, g, fit)
        book.u[0, 0] += 1
        with self.assertRaisesRegex(ValueError, "projection"):
            check_dictionary(book, g, fit)
