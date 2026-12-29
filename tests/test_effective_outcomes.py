"""What the two predictors actually change, including paid branches."""

import os
import tempfile
import unittest
from pathlib import Path

import numpy as np

from scripts.effective import controls
from scripts.effective import outcomes as o
from scripts.effective.outcomes import Metric as M
from scripts.workbench.protocol import EXE, Experiment, build, pair, run


class Counting(unittest.TestCase):
    def test_swapped_declarations_and_large_weights(self):
        old = np.array([[1, 2], [0, 255], [3, 0]], np.uint8)
        new = np.array([[2, 1], [0, 255], [0, 0]], np.uint8)
        original = np.zeros((3, 5), int)
        edit = np.array([[0, 1, 0, 0, 0], [0, 0, 0, 0, 0], [2, 1, 0, 0, 0]])
        c = o.Impact(old, new, original, edit)
        n = c.numbers(1)
        self.assertEqual(
            (n[M.N], n[M.PIECES], n[M.OLD], n[M.NEW], n[M.NET]), (1, 48, 12, 10, -2)
        )
        self.assertEqual(
            (n[M.GAIN_A], n[M.GAIN_B], n[M.LOSS_A], n[M.LOSS_B]), (1, 1, 3, 1)
        )
        self.assertEqual(
            (n[M.CHANGED], n[M.OPENING], n[M.LATER], n[M.DOWN]), (2, 1, 1, 1)
        )
        self.assertEqual((n[M.A_FOR_B], n[M.B_FOR_A]), (1, 1))
        self.assertEqual(n.dtype, np.int64)
        self.assertEqual((n * 100_000_000)[M.PIECES], 4_800_000_000)
        with self.assertRaises(ValueError):
            o.Impact(old, new, original, original).numbers(1)

    def test_eligible_means_have_one_vote_per_job(self):
        # One B has a single change, another nine unchanged variants.
        sub = np.zeros((3, len(M)), np.int64)
        sub[:, M.N] = [1, 9, 0]
        sub[:, M.SWITCH] = [1, 0, 0]
        sub[:, M.CONTEXTS] = [576, 5184, 0]
        sub[:, M.PIECES] = sub[:, M.CONTEXTS] * 16
        sub[:, M.CHANGED] = [144, 0, 0]
        sub[:, M.NET] = [-144, 0, 0]
        v = o.rates(sub)
        np.testing.assert_array_equal(
            v[[M.SWITCH, M.CHANGED, M.NET]], [0.5, 0.125, -0.125 / 16]
        )
        self.assertIsNone(o.rates(sub[2:]))

    def test_reject_incomplete_transition_table(self):
        with tempfile.TemporaryDirectory() as tmp:
            path = Path(tmp) / "transitions.tsv"
            path.write_text(
                "b kind predictor original first second n i v j w i2 v2 j2 w2\n"
            )
            with self.assertRaises(ValueError):
                o.read_transitions(path)


@unittest.skipUnless("CAM_ADVANCE" in os.environ, "requires the comparison trial bank")
class Comparison(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        build()
        cls.study = o.Study(Path(os.environ["CAM_ADVANCE"]))

    def test_measure_both_signs(self):
        for b, old, new, g, l, up, down in [
            (4517, 4988, 4851, 82, 219, 0, 104),
            (4518, 5209, 5250, 106, 65, 41, 0),
        ]:
            c = self.study.compare(b, 0, 1)
            n = c.numbers(1)
            self.assertEqual(
                (n[M.OLD], n[M.NEW], n[M.UP], n[M.DOWN]), (old, new, up, down)
            )
            self.assertEqual(
                (n[M.GAIN_A] + n[M.GAIN_B], n[M.LOSS_A] + n[M.LOSS_B]), (g, l)
            )
            self.assertEqual((n[M.CHANGED], n[M.OPENING]), (104, 104))
            if b == 4517:
                self.assertEqual(n[M.A_FOR_B], 39)
        self.assertEqual(self.study.compare(4120, 0, 1).numbers(1)[M.NET], 41)
        for key in [(4517, 3, 1), (4517, 1, 3), (6001, 0, 1), (3920, 1, 2)]:
            with self.assertRaises(ValueError):
                self.study.compare(*key)

    def test_branch_losses(self):
        c = self.study.compare(4881, 4, 2)
        n = c.numbers(1)
        self.assertEqual(
            (n[M.OLD], n[M.NEW], n[M.OPENING], n[M.DOWN]), (6168, 5949, 174, 174)
        )
        self.assertEqual((n[M.OPEN_DOWN], n[M.LATER_DOWN]), (91, 83))
        self.assertEqual(c.delta[0], -2)
        self.assertEqual(c.change[0], 1)
        np.testing.assert_array_equal(c.old[0] ^ c.new[0], [0, 68])
        np.testing.assert_array_equal(
            [
                [np.count_nonzero((c.change == i) & (c.delta == -j)) for j in range(3)]
                for i in range(3)
            ],
            [[99, 0, 0], [220, 49, 34], [83, 80, 11]],
        )

    def test_reuse_matches_the_edited_paid_trials(self):
        for a, b, edits, old, new in [
            (3929, 4517, [(88, 6), (95, 5)], 0, 1),
            (3921, 4881, [(116, 1)], 4, 2),
            (3932, 4518, [(37, 6), (97, 5)], 0, 1),
        ]:
            raw = pair(a, b, *edits)
            e = Experiment.read(raw, run(raw))
            c = self.study.compare(b, old, new)
            i = np.flatnonzero(self.study.first.ids == a)[0]
            for k, actual in [(old, c.old), (new, c.new)]:
                both = list(zip(*(e.joined(k, h) for h in range(1, 9))))
                masks = [
                    sum(t.declared << j for j, t in enumerate(rows)) for rows in both
                ]
                np.testing.assert_array_equal(masks, actual[i])

    def test_worst_choices_allow_the_original(self):
        # B4120 gains on the edit. B4517 loses for either spelling here.
        t = np.array(
            [
                [4120, 5, 1, 0, 1, 255, 1, 88, 16, 255, 0, 255, 0, 255, 0],
                [4517, 13, 1, 0, 0, 1, 100, 88, 5, 95, 6, 88, 6, 95, 5],
                [4517, 1, 1, 0, 1, 255, 3, 0, 1, 255, 0, 255, 0, 255, 0],
            ]
        )
        worst = o.worst(self.study, t)
        self.assertEqual(
            worst[0].tolist(), [1, 4517, 1, 0, 1, 0, 1, 255, 0, 4988, 4851, -137]
        )
        self.assertEqual(len(worst), 1)
        np.testing.assert_array_equal(worst, o.worst(self.study, t[::-1]))

    def test_paired_aggregation_and_piece_comparisons(self):
        # The second orientation recovers the original message on B4518.
        rows = np.array(
            [
                [4517, 13, 1, 0, 0, 1, 100, 88, 5, 95, 6, 88, 6, 95, 5],
                [4518, 13, 1, 1, 0, 1, 1, 37, 5, 97, 6, 37, 6, 97, 5],
                [4517, 2, 1, 0, 1, 255, 1, 2, 1, 255, 0, 255, 0, 255, 0],
            ]
        )
        result = o.summarize(self.study, rows)
        t = result.totals
        np.testing.assert_array_equal(
            result.jobs,
            [
                [1, 4517, 4517, 0, 201, 101, 4988, 4851, 4988, -137 * 101],
                [1, 4518, 4517, 1, 2, 1, 5250, 5209, 5250, -41],
            ],
        )

        edits = np.stack(
            [
                self.study.compare(4517, 0, 1).delta * 101,
                self.study.compare(4518, 1, 0).delta,
            ]
        )
        np.testing.assert_array_equal(result.by_a[:, 0], np.ones(576, int))
        np.testing.assert_array_equal(result.by_a[:, 1], self.study.first.ids)
        np.testing.assert_array_equal(result.by_a[:, 2], edits.clip(min=0).sum(axis=0))
        np.testing.assert_array_equal(result.by_a[:, 3], -edits.clip(max=0).sum(axis=0))
        np.testing.assert_array_equal(result.by_a[:, 4], edits.sum(axis=0))
        conflict = rows.copy()
        conflict[-1, 3] = 1
        with self.assertRaisesRegex(ValueError, "original"):
            o.summarize(self.study, conflict)

        def get(scope, contrast):
            x = t[(t[:, 0] == 1) & (t[:, 1] == scope) & (t[:, 2] == contrast)]
            self.assertEqual(len(x), 1)
            return x[0, 5:]

        first, second, swap, edits = [get(104, j) for j in [1, 2, 3, 4]]
        self.assertEqual(first[M.NET], -41)
        self.assertEqual(second[M.NET], -13700)
        self.assertEqual(swap[M.NET], -13700 + 41)
        self.assertEqual(swap[M.PIECES], 101 * 9216)
        self.assertEqual(swap[M.GAIN_A] + swap[M.GAIN_B], 8200 + 106)
        np.testing.assert_array_equal(edits, first + second)
        self.assertEqual(get(0, 4)[M.NET], -41 - 137 * 101)
        self.assertEqual(get(0, 4)[M.SWITCH], 102)
        self.assertEqual(get(0, 4)[M.N], 203)
        self.assertEqual(get(0, 4)[M.N], get(0, 4)[M.SWITCH] + 101)
        self.assertEqual(get(4, 4)[M.N], 0)
        self.assertTrue(all(tuple(x[:3]) != (1, 4, 4) for x in result.means))

    def test_reject_malformed_transcript(self):
        q = pair(3921, 4517, (116, 1))
        q = q[:4] + b"\x04" + q[5:]
        response = run(q)
        self.assertEqual(Experiment.read(q, response).reduced.hybrid, 6)
        start = 15 + 2 * 52 + 2 * 225 + 2 * 450 + 225
        trial = start + 4 + 4 * response[start + 3]
        for offset, value in [
            (15, 3),
            (16, 8),
            (67, 3),
            (15 + 31, 0),
            (67 + 31, 0 if response[67 + 31] else 1),
            (trial + 1, 3),
            (trial + 2, 0),
            (trial + 2, 2),
            (trial + 3, 2),
            (trial + 6, 1),
        ]:
            with self.subTest(offset=offset, value=value):
                bad = bytearray(response)
                bad[offset] = value
                with self.assertRaises(ValueError):
                    Experiment.read(q, bad)
        with self.assertRaises(ValueError):
            Experiment.read(q, response[:-1])

    def test_physical_guard_uses_both_limit_maps(self):
        from unittest.mock import patch

        saved = controls._experiment

        def damaged(changes, exe):
            job = saved(changes, exe)
            job.limits = bytes([1]) + job.limits[1:]
            job.original_limits = bytes([1]) + job.original_limits[1:]
            return job

        with (
            patch.object(controls, "_experiment", damaged),
            self.assertRaisesRegex(ValueError, "limits"),
        ):
            controls.examine(self.study, EXE)

    def test_interacting_physical_controls(self):
        rows = controls.examine(self.study, EXE)
        self.assertEqual(rows[1].best, 8)
        self.assertEqual(rows[4].best, 9)
        self.assertEqual(rows[3].best, 8)
        self.assertEqual(rows[3].openings, (3317, 4002))
        self.assertEqual(rows[4].openings, (1860, 2003, 2004))
        self.assertEqual(max(rows[3].scores + rows[4].scores), 16)
        self.assertEqual((rows[5].paths, rows[5].same_trials), (2, True))
        self.assertEqual(rows[5].reduced.student, 1)
        self.assertEqual((rows[8].paths, rows[8].same_trials), (5, True))
        self.assertEqual(rows[8].reduced.hybrid, 2)
        self.assertEqual(rows[11].reduced.student, 1)
        self.assertEqual(rows[12].raw.student, 0)
        self.assertEqual(rows[13].raw.student, 1)
        self.assertEqual(rows[12].engaged, rows[13].engaged)
        self.assertEqual(rows[12].engaged, 16)
