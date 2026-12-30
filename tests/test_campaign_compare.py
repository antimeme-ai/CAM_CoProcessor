"""Promotion requires all prespecified contrasts under both task families."""

import os
import unittest
from dataclasses import replace
from pathlib import Path

import numpy as np

from scripts.campaign import compare, evaluate, registry, sealed, statistics
from scripts.campaign.registry import PRIMARY, RIVALS, Arm, Model


def example():
    return tuple(
        compare.Condition(f, r, 0.01, 0.001, 0.04, 0.02) for f in (0, 1) for r in RIVALS
    )


class Promotion(unittest.TestCase):
    def test_require_named_rivals_and_both_families_exactly_once(self):
        positive = example()
        self.assertEqual(len(positive), 38)
        self.assertTrue(compare.promote(positive, 0, 1))
        self.assertFalse(compare.promote(positive, 0, 0))
        self.assertFalse(compare.promote(positive, 0, 2))
        self.assertFalse(compare.promote(positive, 1, 1))
        for bad in (
            positive[1:],
            positive + (positive[0],),
            positive[:6] + positive[7:] + (positive[-1],),
        ):
            with self.assertRaises(ValueError):
                compare.promote(bad, 0, 1)
        for i, c in enumerate(positive):
            for bad in (
                replace(c, low=0),
                replace(c, transfer=0),
                replace(c, low=-1.0e-14),
            ):
                self.assertFalse(
                    compare.promote(positive[:i] + (bad,) + positive[i + 1 :], 0, 1)
                )

    def test_control_identities_before_sampling(self):
        for size in (64, 512, 4096):
            target, ref = compare.variants(size)
            methods = registry.methods(size)
            self.assertEqual(len(set(target.tolist())), len(target))
            for a, b in zip(target, ref, strict=True):
                x, y = methods[a], methods[b]
                self.assertEqual(x.model.arm, y.model.arm)
                self.assertEqual(y.model.source, 1)
                self.assertEqual(x.model.starts, y.model.starts)
                self.assertNotEqual(x, y)
                if x.model.source > 1:
                    self.assertEqual(x.view, y.view)
            cols, rivals = compare.learned(size)
            self.assertEqual(len(cols), 20 + int(size == 512))
            for a, b in zip(cols, rivals, strict=True):
                x, y = methods[a], methods[b]
                self.assertEqual(x.model.arm, y.model.arm)
                self.assertEqual(y.model.source, 2)
                self.assertEqual(int(x.view), 1)
                self.assertNotEqual(x, y)


DEV = os.environ.get("CAM_CAMPAIGN_DEV")


@unittest.skipUnless(DEV, "specify development evaluation root")
class Rehearsal(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        p = Path(DEV)
        ledger = sealed.Ledger.open(p / "offers", 0)
        data = evaluate.validated(p / "bills", ledger)
        cls.cohort = statistics.gather(data, 0, 512)
        cls.a = compare.assess(cls.cohort, 13, 0)

    def test_development_values_match_direction_and_exact_counts(self):
        c = self.cohort
        a = self.a
        cash = c.panel(13, 0).cash
        d = c.panel(13, 0).den
        j = c.methods.index(PRIMARY)
        self.assertAlmostEqual(a.mean[j], 69.731744, places=6)
        self.assertAlmostEqual(
            a.productive.mean[j], 69.73174416528236 - 69.36100941893865
        )
        self.assertAlmostEqual(a.regret.mean[j], 69.81238351958933 - 69.73174416528236)
        self.assertAlmostEqual(
            a.share[j], (69.73174416528236 - 66.8) / (69.81238351958933 - 66.8)
        )
        for i in range(len(c.methods)):
            x = cash[:, j] - cash[:, i]
            self.assertEqual(a.primary.wins[i], sum(x > 0))
            self.assertEqual(a.primary.ties[i], sum(x == 0))
            self.assertEqual(a.primary.losses[i], sum(x < 0))
            self.assertAlmostEqual(a.primary.mean[i], x.mean() / d)
        self.assertEqual(a.bill.first[j], 4956)

    def test_what_if_we_already_learn_from_productive_evidence(self):
        c = self.cohort
        a = self.a
        j = c.methods.index(Model(Arm.MIX8).method())
        k = c.methods.index(Model(Arm.MIX8, 2).method())
        p = np.flatnonzero(a.training.methods == j)[0]
        self.assertEqual(a.training.ref[p], k)
        self.assertAlmostEqual(
            a.training.paired.mean[p], 69.76639302042489 - 69.69314619082667
        )
        self.assertEqual(
            a.training.bill.first[p],
            int(np.ceil((132266 / 72) / (69.76639302042489 - 69.69314619082667))),
        )
        self.assertGreater(a.training.bill.first[p], a.bill.first[j])
        for pos, i in enumerate(a.variants.methods):
            other = a.variants.ref[pos]
            self.assertAlmostEqual(
                a.variants.paired.mean[pos], a.mean[i] - a.mean[other]
            )

    def test_use_original_world_and_same_family_for_transfer(self):
        other = compare.assess(self.cohort, 14, 0)
        group = compare.conditions(self.a, other)
        self.assertEqual([x.rival for x in group], list(RIVALS))
        for t in group:
            k = self.cohort.methods.index(t.rival)
            self.assertEqual(t.transfer, other.primary.mean[k])
            self.assertEqual(t.low, self.a.primary.low[k])
        for changed in [
            replace(other, draw=1),
            replace(other, family=1),
            replace(other, n=64),
            self.a,
        ]:
            with self.assertRaises(ValueError):
                compare.conditions(self.a, changed)

    def test_new_price_and_new_decision_have_separate_values(self):
        c = self.cohort
        q = compare.adaptation(c, 0)
        j = c.methods.index(PRIMARY)
        ids = sealed.where(c.n, PRIMARY)
        s = c.sheet.value
        delta = s[:, 1, 0, ids, 0] - s[:, 0, 0, ids, 0]
        self.assertAlmostEqual(q.bill.mean[j], delta.mean())
        self.assertAlmostEqual(
            q.at_new.mean[j], (delta + s[:, 0, 0, ids, 2] / 2).mean()
        )
        self.assertAlmostEqual(
            q.at_old.mean[j], (delta + s[:, 1, 0, ids, 2] / 2).mean()
        )
        self.assertAlmostEqual(delta[9, 0] + s[9, 0, 0, ids[0], 2] / 2, -0.141867027712)
        self.assertGreaterEqual(q.at_new.mean[4], 0)
        self.assertLessEqual(q.at_old.mean[4], 0)
        for k in (0, 2):
            self.assertEqual(q.at_new.ties[k], 12)
            self.assertEqual(q.at_old.ties[k], 12)
        self.assertEqual(q.bill.mean[0], -2.0)
