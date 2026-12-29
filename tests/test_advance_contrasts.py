"""Conjunctive promotion tests on invented outcomes with intentionally exact ties."""

import unittest
from dataclasses import replace
from fractions import Fraction

from scripts.advance.contrasts import (
    COMPARATORS,
    Outcome,
    assess,
    contrasts,
    members,
)
from scripts.advance.fit import SEEDS


class ContrastTest(unittest.TestCase):
    def setUp(self):
        def row(n):
            return Outcome(
                n,
                (n - 8, 4, 4),
                Fraction(1, 2),
                Fraction(1, 4),
                Fraction(3),
                Fraction(-1, 4),
                7.1,
            )

        self.groups = members(1)
        self.assertEqual(len({s for group in self.groups.values() for s in group}), 97)
        self.assertEqual(len(members(3)), len(self.groups) - 1)
        self.s = {i: row(9) for group in self.groups.values() for i in group}
        self.s[5] = row(10)
        self.s[8] = row(16)
        self.s[6] = row(17)
        for seed in SEEDS:
            self.s[300 + seed] = Outcome(
                13,
                (5, 5, 3),
                Fraction(2, 3),
                Fraction(1, 2),
                Fraction(10, 3),
                Fraction(1, 4),
                7.3,
            )
        self.assertTrue(
            {9, 10, 11, 12, 13, 100, 200, 400, 500, 700, 1400, 1500}.issubset(
                COMPARATORS
            )
        )
        self.assertTrue({6, 7, 8, 14, 15, 16, 17, 300, 2200}.isdisjoint(COMPARATORS))

    def test_exact_half_and_asymmetry(self):
        report = contrasts(self.groups, self.s, [])
        c = report[100]
        self.assertEqual(c.delta.total, 4)
        self.assertEqual(c.delta.b, (4, 1, -1))
        self.assertEqual(c.seed_wins, 5)
        self.assertEqual(c.family_wins, 2)
        self.assertEqual(c.delta.joint, Fraction(1, 3))
        self.assertEqual(c.delta.tree, Fraction(1, 6))
        self.assertEqual(c.delta.assignment, Fraction(1, 2))
        self.assertEqual(c.leave, (4,) * 5)
        self.assertEqual(report[300].recovery, Fraction(1, 2))
        self.assertEqual(report[300].useful, 1)
        self.assertTrue(all(ok == 1 for _, _, ok in assess(report)))
        self.s[153] = replace(self.s[153], total=13, b=(5, 5, 3))
        report = contrasts(self.groups, self.s, [])
        c = report[100]
        self.assertEqual(c.seed_wins, 4)
        self.assertEqual(c.differences, (4, 4, 4, 0, 4))
        self.assertEqual(c.leave, (3, 3, 3, 4, 3))
        self.assertTrue(all(ok == 1 for _, _, ok in assess(report)))

    def test_overlap_is_independent_of_per_contrast_counts(self):
        from scripts.advance.contrasts import overlap

        for arm, seed in ((100, 11), (400, 71)):
            self.s[arm + seed] = replace(self.s[arm + seed], total=14, b=(6, 4, 4))
        r = contrasts(self.groups, self.s, [])
        self.assertEqual((r[100].seed_wins, r[400].seed_wins), (4, 4))
        self.assertEqual(overlap(r), (3, 2))

    def test_missing_and_failed(self):
        def states():
            return [ok for _, _, ok in assess(contrasts(self.groups, self.s, []))]

        original = self.s.copy()
        self.s = {k: replace(v, tree=None) for k, v in original.items()}
        self.assertIn(-1, states())
        self.s = original
        self.s[8] = self.s[5]
        self.assertIsNone(contrasts(self.groups, self.s, [])[300].recovery)
        self.assertIn(-1, states())
        self.s[8] = self.s[6]
        self.assertIn(0, states())
        self.s[8] = replace(self.s[6], total=16, b=(8, 4, 4))
        self.assertIn(
            -1, [ok for _, _, ok in assess(contrasts(self.groups, self.s, [411]))]
        )
        self.assertIn(
            0, [ok for _, _, ok in assess(contrasts(self.groups, self.s, [311]))]
        )
        # Ties in a required rate cannot count as strict wins.
        for seed in SEEDS:
            self.s[400 + seed] = replace(self.s[400 + seed], opening=Fraction(1, 2))
        self.assertIn(0, states())

    def test_gate_requires_paired_seeds_families_and_assignment(self):
        def blocked():
            return any(
                ok == 0 for _, _, ok in assess(contrasts(self.groups, self.s, []))
            )

        saved = self.s.copy()
        for seed in SEEDS[:2]:
            self.s[100 + seed] = replace(self.s[100 + seed], total=14, b=(6, 4, 4))
        self.assertTrue(blocked())
        self.s = saved.copy()
        for seed in SEEDS:
            self.s[400 + seed] = replace(self.s[400 + seed], b=(1, 5, 3))
        self.assertTrue(blocked())
        self.s = saved
        for seed in SEEDS:
            self.s[300 + seed] = replace(self.s[300 + seed], assignment=0)
        self.assertTrue(blocked())

    def test_unknown_fallback_or_impossible_assignment(self):
        from scripts.advance.contrasts import _eligible

        r = {
            "tree": 2,
            "opening": 1,
            "joint_cases": 0,
            "hits": 1,
            "hits_opening": 1,
            "joint_total": 0,
            "advantage": 9999,
            "wins": 1,
            "losses": 0,
        }
        with self.assertRaises(ValueError):
            _eligible([r], 8)
        r["advantage"] = 16
        self.assertEqual(_eligible([r], 8), [(2, 1, 0)])
        r["losses"] = 8
        with self.assertRaises(ValueError):
            _eligible([r], 8)
        for k in (1, 13, 2211):
            with self.subTest(k=k), self.assertRaises(ValueError):
                contrasts(self.groups, self.s, [k])
        result = contrasts(self.groups, self.s, [211])
        self.assertEqual(result[2200].failed, 1)

    def test_unequal_slices_and_malformed_joins(self):
        self.s[13] = replace(self.s[13], tree=None)
        with self.assertRaises(ValueError):
            contrasts(self.groups, self.s, [])
        self.s[13] = replace(self.s[9], b=(4, 4, 4))
        with self.assertRaises(ValueError):
            contrasts(self.groups, self.s, [])
        self.s[13] = self.s[10]
        self.s[1501] = self.s[10]
        with self.assertRaises(ValueError):
            contrasts(self.groups, self.s, [])
