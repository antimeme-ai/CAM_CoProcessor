"""Trace comparisons must fail on a wrong message, body handoff or declaration."""

import os
import shutil
import subprocess
import tempfile
import unittest
from pathlib import Path

import numpy as np

from scripts.advance.data import Bank, Fold, Goals
from scripts.advance.decisions import First, Pairs, Second
from scripts.advance.fit import Bundle, arrays
from scripts.advance.forecast import export
from scripts.advance.network import predict, select
from scripts.advance.replay import Runner, examples
from tests.test_advance_forecast import dummy


class Examples(unittest.TestCase):
    def test_select_by_utility_and_strictness(self):
        actual = np.array([[8, 9, 10, 7], [1, 2, 2, 3]])
        exact = np.array([[8, 9, 10, 9], [3, 2, 5, 3]])
        blind = np.array([[7, 7, 10, 9], [3, 2, 4, 3]])
        hybrid = np.array([[4, 8, 7, 9], [3, 2, 5, 3]])
        opening = np.array([[1, 0, 1, 0], [0, 0, 0, 0]])
        tree = opening.copy()
        tree[0, 3] = 2
        cases = examples(actual, exact, blind, hybrid, (tree, opening))
        self.assertEqual(
            cases[:6],
            [(1, 0, 0), (2, 1, 2), (3, 0, 1), (4, 0, 3), (5, 0, 0), (6, 1, 2)],
        )
        self.assertEqual(
            cases[6:],
            [
                (7, 0, 0),
                (7, 0, 1),
                (8, 0, 1),
                (8, 0, 3),
                (9, 0, 0),
                (9, 0, 1),
                (10, 0, 1),
                (10, 0, 3),
            ],
        )
        self.assertEqual(examples(exact, exact, exact, exact, None), [(1, 0, 0)])
        with self.assertRaises(ValueError):
            examples(exact, actual, blind, hybrid, None)


@unittest.skipUnless(shutil.which("cargo"), "needs Rust")
class NativeCheck(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        temp = tempfile.TemporaryDirectory()
        cls.addClassCleanup(temp.cleanup)
        cls.root = Path(temp.name)
        deploy = cls.root / "deploy"
        dummy(deploy)
        model = cls.root / "311.bin"
        export(deploy, model)
        subprocess.run(
            ["cargo", "build", "--release", "--bin", "cam-advance", "--quiet"],
            check=True,
        )
        exe = (
            Path(os.environ.get("CARGO_TARGET_DIR", "target"))
            / "release"
            / "cam-advance"
        )
        subprocess.run([exe, "bands", cls.root / "grids"], check=True)
        subprocess.run(
            [exe, "bank", "development", cls.root / "development"], check=True
        )
        cls.runner = Runner(exe, model)
        g = Goals(cls.root)
        cls.bank = Bank(cls.root, g, Fold.DEVELOPMENT)
        cls.bands = g.bands(cls.bank.b_ids)
        cls.rows = Bundle.load(deploy / "prices.npz").rows
        cls.codes = select(
            predict(cls.bands, arrays(deploy / "311.npz")), cls.rows.active
        )

    def test_codes_and_canonical_plans(self):
        b = self.bank
        np.testing.assert_array_equal(self.runner.messages(self.bands), self.codes)
        plans = self.runner.plans(b, self.rows)
        self.assertEqual(len(plans), len(b.menu.ids) * int(self.rows.active.sum()))
        self.assertEqual(
            np.unique(plans[:, 1]).tolist(), np.flatnonzero(self.rows.active).tolist()
        )
        with self.assertRaises(ValueError):
            self.runner.check_messages(self.bands, self.codes[::-1] + 1)

    def test_subprocess_cost_is_separate(self):
        r = Runner(self.runner.exe, self.runner.model)
        r.messages(self.bands)
        self.assertEqual(len(r.costs), 1)
        mode, units, wall, cpu = r.costs[0]
        self.assertEqual((mode, units), (1, 9))
        self.assertGreater(wall, 0)
        self.assertGreaterEqual(cpu, 0)

    def test_trace_and_corrupted_expectations(self):
        b = self.bank
        p = Pairs(First(b), Second(b))
        code = int(self.codes[4])
        row = p.plans(self.rows)[0, code]
        part = int(b.menu.a[row, 2])
        total = int(p.value(row, 4))
        traces = self.runner.replay(b, b, 901, 2193, part, code, total)
        self.assertEqual(traces.shape, (8, 2, 19))
        np.testing.assert_array_equal(traces[:, 0, 1:], b.at[row])
        np.testing.assert_array_equal(traces[:, 0, 12], traces[:, 1, 3])
        self.assertEqual(int(traces[:, :, 13].sum()), total)
        for args in (
            (part, 8, total),
            (part, code, total + 1),
            (part ^ 1, code, total),
        ):
            with self.assertRaises(ValueError):
                self.runner.replay(b, b, 901, 2193, *args)
        saved = b.bt[4].copy()
        try:
            b.bt[4, :, 3] = 9 - b.bt[4, :, 3]
            with self.assertRaises(ValueError):
                self.runner.replay(b, b, 901, 2193, part, code, total)
        finally:
            b.bt[4] = saved
