"""All required comparisons must have a positive, unrounded margin."""

import unittest
from dataclasses import replace
from fractions import Fraction
from pathlib import Path
from tempfile import TemporaryDirectory
from types import SimpleNamespace
from unittest.mock import patch

from scripts.drift import compare, ledger, outcomes, score
from tests.test_drift_ledger import four
from tests.test_drift_outcomes import Measured, as_study


class Grid(unittest.TestCase):
    def setUp(self):
        self.calendar = SimpleNamespace(runs=(4, 9, 10), longest=9)
        self.keys = list(score.keys(self.calendar))

    def test_cells(self):
        self.assertEqual(len(set(self.keys)), 81 * 7 * 4 + 8)
        row = score.Key(0, 3, 1, False, 0, 9, True)
        self.assertIn(row, self.keys)
        expected = {
            (j, month, omit, equal, k)
            for j in range(7)
            for month, omit in ((0, 9), (202407, 0), (202408, 0))
            for equal in (False, True)
            for k in (*range(9), 15, 16, 17, 12, 18, 20)
            if not j or k not in (18, 20)
        }
        actual = [
            (v.setting, v.window, v.omit, v.equal, k)
            for v in self.keys
            for k in score.required(v, 9)
        ]
        self.assertEqual(len(actual), 558)
        self.assertEqual(set(actual), expected)
        for v in self.keys:
            if score.required(v, 9):
                self.assertEqual((v.c, v.quarters, v.upper), (3, 1, False))
            if v.omit not in (0, 9):
                self.assertEqual((v.setting, v.c, v.quarters, v.window), (0, 3, 1, 0))

    def test_pass_requires_every_cell(self):
        checks = [
            score.Check(i, v, j, 1, Fraction(1, 2**61))
            for i, v in enumerate(self.keys, 1)
            for j in score.required(v, 9)
        ]
        self.assertTrue(score.verdict(checks, 9))
        for margin in (0, None, Fraction(-1, 2**61)):
            for position in (0, -1):
                bad = checks.copy()
                bad[position] = replace(bad[position], margin=margin)
                self.assertFalse(score.verdict(bad, 9))
        empty = checks.copy()
        empty[0] = replace(empty[0], n=0)
        self.assertFalse(score.verdict(empty, 9))
        for wrong in (checks[:-1], checks + [checks[-1]], checks[:-1] + checks[:1], []):
            with self.assertRaises(ValueError):
                score.verdict(wrong, 9)

    def test_tables(self):
        q = ledger.compute(four(), False)
        diff = compare.analyze(q)
        key = score.Key(0, 3, 1, False, 202407, 0, False)
        row = score.Panel(21, key, q, diff)
        values = score.panel_row(row)
        self.assertEqual(values[:8], (21, 0, 3, 1, 0, 202407, 0, 0))
        self.assertEqual(values[8:14], (4, 4, 1, 4, 4, Fraction(23, 16)))
        self.assertEqual(values[14:17], (2**15 + 2**17, 1 + 4 + 8 + 16 + 32 + 64, 1))
        self.assertEqual(tuple(values[-3:]), (0, 0, 0))
        gates = list(score.checks(row, 9))
        self.assertEqual(len(gates), 15)
        self.assertEqual([x.margin for x in gates if x.rival == 15], [Fraction(-1, 16)])
        self.assertEqual(score.sign(None), None)
        self.assertEqual(score.sign(Fraction(1, 2**100)), 1)
        self.assertEqual(score.sign(Fraction(0)), 0)
        self.assertEqual(score.sign(Fraction(-1, 2**100)), -1)

    def test_synthetic_run(self):
        trial = outcomes.join(as_study(), outcomes.capture(Measured()))
        sample = trial.grid.copy()
        trial = replace(
            trial,
            grid={(s, c, p): rs for s in range(9) for (_, c, p), rs in sample.items()},
        )
        with TemporaryDirectory() as tmp:
            directory = Path(tmp)
            with patch.object(outcomes, "evaluate", return_value=trial) as evaluate:
                self.assertFalse(score.run(directory))
                evaluate.assert_called_once_with(score.PUBLISHED)
            size = 81 * 7 * 4 + 12
            for name, total in (
                ("panels", size),
                ("methods", size * 21),
                ("versus", size * 20),
                ("checks", 558),
                ("runs", 4 * 2 * 21),
            ):
                f = directory / (name + ".tsv")
                lines = f.read_text().splitlines()
                self.assertEqual(len(lines), total + 1)
                n = len(lines[0].split())
                self.assertTrue(all(len(line.split()) == n for line in lines[1:]))
            tests = [
                row.split()
                for row in (directory / "checks.tsv").read_text().splitlines()[1:]
            ]
            self.assertEqual(sum(r[1] == "0" for r in tests), 90)
            self.assertTrue(all(r[-1] == "0" for r in tests if r[2] == "202408"))
            for name in ("tracker", "scale", "lag"):
                self.assertTrue((directory / (name + ".tsv")).stat().st_size > 64)

    def test_prefixes(self):
        book = outcomes.capture(Measured())
        for upper in (False, True):
            rows = [r for r in score.tracking(book) if r[0:2] == (202407, int(upper))]
            self.assertEqual(len(rows), 2)
            self.assertEqual([r[2] for r in rows], [0, 1])
            self.assertEqual([r[3] for r in rows], [2, 4] if upper else [4, 3])
        self.assertIn((202407, 0, 0, 4, 175.0, 175.0, 175.0), list(score.lag(book)))
        self.assertIn((202407, 1, 1, 3, 176.0, 176.0, 176.0), list(score.lag(book)))
        rows = [r for r in score.scales(book) if r[0] == 202407]
        self.assertEqual([r[2:4] for r in rows], [(3, 2), (2, 1)])
        self.assertAlmostEqual(rows[1][-1], 5.0)
