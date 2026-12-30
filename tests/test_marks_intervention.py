"""Changing an imagined response must affect the work through the price only."""

import os
import unittest
from pathlib import Path

import numpy as np
from numpy.testing import assert_array_equal as same

from scripts.advance.data import MASKS
from scripts.marks import calibration, contact, fidelity
from scripts.marks.forecast import Questions
from scripts.marks.intervene import (
    Delta,
    Mode,
    alternatives,
    changes,
    compare,
    decide,
    local,
    support,
)
from scripts.marks.value import BASE
from tests.marks_examples import paid, patches

try:
    from scripts.marks import neural
except ModuleNotFoundError as e:
    if e.name != "torch":
        raise
    neural = None


@unittest.skipUnless(
    Path(os.getenv("CAM_MARKS", "target/release/cam-marks")).exists(), "build cam-marks"
)
class Intervention(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        grid = patches()[0][2:3]
        cls.q = Questions(grid)
        cls.t, cls.u = contact.calibrated(cls.q.bits, paid())
        cls.truth = decide(cls.q, cls.t, cls.u)
        # Published hand-work declaration totals on 576 comparison A jobs.
        cls.j = np.array([[5076, 5015, 4906, 2378, 3386, 5076, 4913]])
        cls.short = calibration.load(BASE / "marks/calibration", short=True)

    def test_base_three_changes(self):
        for col, new, code, miss, loss in [
            (3, 2, 6, 1, 0),
            (1, 2, 0, 0, 0),
            (slice(0, 2), [5, 2], 2, 2, 170),
        ]:
            u = self.u.copy()
            u[0, 0, 36, 81, col] = new
            bad = decide(self.q, self.t, u, self.truth)
            same(bad.codes, [code])
            same(
                bad.plans.count,
                self.truth.plans.count + miss * np.isin(MASKS, [17, 255]),
            )
            effects = changes(self.truth, bad, self.truth, self.j)
            self.assertIsInstance(effects, Delta)
            same(effects.earned, [5076 - loss])
            same(effects.loss, [loss])
            same(effects.gain, [0])
            same(effects.switched, [code != 0])
            same(effects.vectors, [miss != 0])
            same(effects.counts, [2 * int(miss > 0)])
            same(effects.wrong, [2 * int(miss > 0)])
            if code == 2:
                pair = np.where(MASKS == 17)[0][0]
                self.assertEqual(bad.result.count[0, pair], 0)
                self.assertEqual(bad.result.false_positive[0, pair], 2)
            r = support(bad, self.truth)
            same(r[:, 0], MASKS)
            same(r[:, 2], bad.plans.count[0])
            same(r[:, 3], self.truth.plans.count[0])
            same(r[:, 4], bad.result.count[0])
            same(r[:, 5], miss * np.isin(MASKS, [17, 255]))
            same(r[:, 6], 0)

    def test_same_member_different_reply(self):
        from scripts.marks.intervene import SUPPORT, branches

        t = np.zeros_like(self.t)
        u = np.zeros_like(self.u)
        t[0, 0, 0, 3] = 1
        t[0, 4, 0, 3] = 2
        u[0, 0, 0, 1, :2] = [5, 2]
        u[0, 4, 0, 2, :2] = [5, 2]
        before = decide(self.q, t, u)
        t = t.copy()
        t[0, [0, 4], 0, 3] = [2, 1]
        after = decide(self.q, t, u, before)
        same(before.plans.rows, after.plans.rows)
        pair = int(np.flatnonzero(MASKS == 17)[0])
        same(branches(before)[0, pair, :4], [255, 2, 3, 255])
        same(branches(after)[0, pair, :4], [255, 3, 2, 255])
        self.assertEqual(after.result.rerouted[0, pair], 2)
        d = changes(before, after, before, self.j)
        self.assertEqual(d.later[0], 0)
        self.assertGreater(d.reply_plans[0], 0)
        row = support(after, before)[pair]
        self.assertEqual(row[SUPPORT.split().index("reply_plans")], 1)
        self.assertEqual(row[SUPPORT.split().index("new_actions")], 2)

    def test_explicit_partial_continuations(self):
        t = self.t.copy()
        t[0, 3, 36, 11] = 16
        variants = local(self.q, t, paid(), self.short)
        first, second = variants
        self.assertEqual(first.mode, Mode.UNAVAILABLE)
        self.assertEqual(second.mode, Mode.TRANSLATE)
        self.assertEqual(np.count_nonzero(first.u[..., 0] == 255), 16)
        same(np.where(first.u == 255, second.u, first.u), second.u)
        same(t, first.t)
        same(t, second.t)
        bad = decide(self.q, t, first.u, self.truth, missing=True)
        self.assertTrue(
            np.all(
                bad.plans.count <= decide(self.q, t, second.u, self.truth).plans.count
            )
        )

    def test_signed_changes_on_two_jobs(self):
        values = np.array([[1, 2, 3], [2, 4, 0]])
        same(compare(values, np.array([1, 4])), [[1, 2, 3], [8, 16, 0]])
        with self.assertRaises(ValueError):
            compare(values, np.array([1, 0]))

    @unittest.skipUnless(neural is not None, "optional torch")
    def test_only_memory_changes_in_swaps(self):
        for arm in [1, 4]:
            model = neural.Dynamics(arm, None if arm == 4 else neural.Encoder(11), 11)
            free = decide(self.q, *neural.predict(model, self.q.bits), self.truth)
            rare = np.zeros((1, 2, 7, 7), bool)
            rare[0, 0, 2, 5] = True
            variants = {
                int(x.mode): x
                for x in alternatives(
                    model, self.q, self.truth, free, rare, paid(), self.short
                )
            }
            self.assertEqual(
                sorted(variants),
                [1, 2, 3, 4, 5, 6, 7, 8] if arm == 1 else [2, 3, 4, 5, 6, 7, 8],
            )
            same(variants[Mode.TEACHER].t, self.t)
            fixed = fidelity.substitute(free.u, self.u, rare)
            same(variants[Mode.REPAIR].u, fixed)
            for k in [Mode.REPAIR, Mode.REENCODE, Mode.ROTATE, Mode.EQUAL]:
                same(variants[k].t, free.t)
            for k in [Mode.ROTATE, Mode.EQUAL]:
                x = variants[k]
                same(
                    np.sort(x.donor, axis=-1),
                    np.broadcast_to(np.arange(112), x.donor.shape),
                )
                data = free.u[
                    np.arange(len(self.t))[:, None, None],
                    np.arange(8)[None, :, None],
                    x.donor,
                ]
                same(data, x.u)
