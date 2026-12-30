"""Permission and completion multiplicities of cut records."""

import unittest

import numpy as np

from scripts.advance.data import MASKS, MEMBER
from scripts.marks.contact import calibrated
from scripts.marks.physical_check import check
from scripts.marks.reach import weights
from tests.marks_examples import paid, patches


def oracle(t, u, caps, needs, index, matrix, h, f, g):
    """Follow a single member under each starting support on each sibling."""
    single = np.zeros(4, np.int64)
    all_supports = np.zeros(4, np.int64)
    for i, j in enumerate(index):
        if j != matrix:
            continue
        fresh = t[j, :, f]
        for mask in MASKS:
            if not (mask >> h & 1):
                continue
            start = [b for b in range(8) if mask >> b & 1]
            if any(fresh[b, 10 + f // 16] > caps[i, b // 4, f // 16] for b in start):
                continue
            y = fresh[h, 3 + f // 16]
            peers = [b for b in start if fresh[b, 3 + f // 16] == y]
            complete = all((fresh[b, :2] >= needs[i]).all() for b in peers)
            allowed = all(u[j, b, f, g, 2] <= caps[i, b // 4, g // 16] for b in peers)
            row = (1, complete, allowed, allowed and not complete)
            all_supports += row
            if len(start) == 1:
                single += row
    return np.r_[single, all_supports]


def cell(w, j, h, f, g):
    return [
        w.single_first[j, h, f],
        w.single_completed[j, h, f],
        w.individual[j, h, f, g],
        w.live[j, h, f, g],
        w.first[j, h, f],
        w.completed[j, h, f],
        w.admitted[j, h, f, g],
        w.reachable[j, h, f, g],
    ]


def blank():
    return (
        np.zeros((1, 8, 112, 17), np.uint8),
        np.zeros((1, 8, 112, 112, 4), np.uint8),
        np.full((1, 2, 7), 8, np.uint8),
        np.array([[5, 2]], np.uint8),
        np.array([0]),
    )


class Reach(unittest.TestCase):
    def test_per_drawing_counts_and_member_identity(self):
        grid, _, _, bits, caps = patches()
        t, u = calibrated(bits[[2, 0, 1, 3]], paid())
        needs = np.tile(np.uint8([5, 2]), (5, 1))
        index = np.array([1, 2, 0, 0, 0], dtype=">u4")
        w = weights(t, u, caps, needs, index)
        cuts = check(grid, t, u, caps, needs, index).cuts
        totals = np.column_stack(
            (
                cuts.first.sum(1),
                cuts.completed.sum(1),
                cuts.proposals.sum(1),
                cuts.admitted.sum(1),
                cuts.reachable.sum(1),
                cuts.individual,
                cuts.individual_reachable,
            )
        )
        np.testing.assert_array_equal(w.totals, totals)
        self.assertEqual(w.totals.dtype, np.int64)
        self.assertEqual(w.individual.sum(), 57556)
        self.assertEqual(w.reachable.sum(), 237118)
        for counts, column in (
            (w.first, 0),
            (w.completed, 1),
            (w.admitted, 3),
            (w.reachable, 4),
            (w.individual, 5),
            (w.live, 6),
        ):
            for j in range(len(t)):
                self.assertEqual(counts[j].sum(), totals[index == j, column].sum())
        np.testing.assert_array_equal(w.before, w.first - w.completed)
        # Sample across slots and members, including the unused fourth matrix.
        rng = np.random.default_rng(116)
        for j, h, f, g in rng.integers([4, 8, 112, 112], size=(384, 4)):
            wanted = oracle(t, u, caps, needs, index, j, h, f, g)
            np.testing.assert_array_equal(cell(w, j, h, f, g), wanted)

    def test_completion_and_admission_use_the_observed_group(self):
        t, u, caps, needs, index = blank()
        # Invent independent fields. In 17 members 0 and 4 report the same
        # zero despite different minima. Only member 0 has already finished.
        f, g = 103, 20
        t[0, :, f, 3:10] = np.arange(8)[:, None]
        t[0, 4, f, 9] = 0
        t[0, 0, f, :2] = [5, 2]
        t[0, 4, f, 16] = 2
        # Opening refusal by member 1 blocks support 255 before it can split.
        t[0, 1, f, 16] = 9
        # A conflicting survivor blocks g even though its final reply differs.
        caps[0, 1, 1] = 3
        u[0, 4, f, g] = [0, 0, 4, 4]
        w = weights(t, u, caps, needs, index)
        self.assertEqual(cell(w, 0, 0, f, g), [1, 1, 1, 0, 2, 1, 1, 0])
        self.assertEqual(cell(w, 0, 0, f, g + 1), [1, 1, 1, 0, 2, 1, 2, 1])
        self.assertEqual(cell(w, 0, 4, f, g), [1, 0, 0, 0, 2, 0, 0, 0])
        self.assertEqual(w.before[0, 0, f], 1)
        # Distinguishing member 4 now makes g permitted but unreachable for 0.
        t[0, 4, f, 9] = 1
        changed = weights(t, u, caps, needs, index)
        self.assertEqual(cell(changed, 0, 0, f, g), [1, 1, 1, 0, 2, 2, 2, 0])

    def test_repeated_drawings_retain_their_own_demands(self):
        t, u, caps, needs, _ = blank()
        n = 5000
        t[..., :2] = [5, 2]
        caps = np.repeat(caps, n, axis=0)
        needs = np.repeat(needs, n, axis=0)
        needs[1::4, 0] = 6
        w = weights(t, u, caps, needs, np.zeros(n, dtype=np.uint64))
        for field in (
            w.first,
            w.completed,
            w.before,
            w.single_first,
            w.single_completed,
        ):
            self.assertEqual(field.shape, (1, 8, 112))
            self.assertEqual(field.dtype, np.int32)
        for field in (w.individual, w.live, w.admitted, w.reachable):
            self.assertEqual(field.shape, (1, 8, 112, 112))
            self.assertEqual(field.dtype, np.int32)
        for h, appearances in enumerate(MEMBER.sum(0)):
            np.testing.assert_array_equal(w.individual[0, h], n)
            np.testing.assert_array_equal(w.live[0, h], n // 4)
            np.testing.assert_array_equal(w.admitted[0, h], n * appearances)
            np.testing.assert_array_equal(w.reachable[0, h], n // 4 * appearances)
        np.testing.assert_array_equal(w.totals[:, 2], 49 * 112**2)
        np.testing.assert_array_equal(w.totals[:, 4], (needs[:, 0] == 6) * 49 * 112**2)

    def test_reject_incomplete_or_misaligned_inputs(self):
        args = blank()
        t, u, caps, needs, _ = args
        for i, bad in [
            (0, t[0]),
            (1, u[..., :3]),
            (2, caps.astype(float)),
            (3, needs[:, :1]),
            (3, needs[:, ::-1]),
            (4, [-1]),
            (4, [1]),
            (4, [0.0]),
            (4, [0, 0]),
        ]:
            with self.assertRaises(ValueError):
                weights(*args[:i], bad, *args[i + 1 :])
        for a in (t, u, caps, needs):
            old = a.flat[-1]
            a.flat[-1] = 255
            with self.assertRaises(ValueError):
                weights(*args)
            a.flat[-1] = old
