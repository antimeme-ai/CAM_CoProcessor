"""Compare direct stock inspection to the compressed permission rule."""

import unittest
from collections import defaultdict

import numpy as np

from scripts.advance.data import MASKS, SIZE
from scripts.marks.contact import calibrated
from scripts.marks.geometry import compile_grid
from scripts.marks.physical_check import check
from tests.marks_examples import paid, patches


def expected(t, u, caps, needs, limit):
    """Direct per-prior enumeration using supplied marks and footprint caps."""
    bounds = np.repeat(caps[np.arange(8) // 4], 16, axis=1)
    starts = np.ones((8, limit), bool)
    for f in range(112):
        starts[:, f] = t[:, f, 10 + f // 16] <= bounds[:, f]
    answer = np.zeros((4, len(MASKS)), np.int64)
    for k, mask in enumerate(MASKS):
        members = [i for i in range(8) if mask >> i & 1]
        for f in range(limit):
            if not all(starts[h, f] for h in members):
                continue
            answer[0, k] += len(members)
            groups = defaultdict(list)
            for h in members:
                reply = t[h, f, 3 + f // 16] if f < 112 else 0
                groups[int(reply)].append(h)
            for group in groups.values():
                done = f < 112 and (t[group, f, :2] >= needs).all()
                if f >= 112:
                    allowed = starts[group].all(axis=0).sum()
                else:
                    cuts = (u[group, f, :, 2] <= bounds[group]).all(axis=0)
                    allowed = cuts.sum() + limit - 112
                answer[2, k] += len(group) * allowed
                if done:
                    answer[1, k] += len(group)
                else:
                    answer[3, k] += len(group) * allowed
    return answer


def inputs(grid):
    c = compile_grid(grid)
    t, u = calibrated(c.bits, paid())
    return t, u, c.caps, c.needs


def synthetic():
    grid = np.zeros((3, 225, 2), np.uint8)
    grid[:, [64, 90], 0] = [5, 2]
    grid[0, :, 1] = 16
    grid[1, :, 1] = grid[1, :, 0]
    grid[2, :, :] = 0
    grid[2, :, 1] = 6
    # Row four. Inward steps have opposite signs, and the low site occurs first.
    grid[2, [117, 111], 0] = [6, 1]
    return grid


class PhysicalCheck(unittest.TestCase):
    def compare(self, grid, t, u, caps, needs, index):
        result = check(grid, t, u, caps, needs, index)
        for size, r in [(115, result), (112, result.cuts)]:
            for i, j in enumerate(index):
                want = expected(t[j], u[j], caps[i], needs[i], size)
                for actual, row in zip(
                    [r.first, r.completed, r.admitted, r.reachable], want, strict=True
                ):
                    self.assertEqual(actual.dtype, np.int64)
                    np.testing.assert_array_equal(actual[i], row)
            np.testing.assert_array_equal(
                r.proposals, np.tile(SIZE * size**2, (len(grid), 1))
            )
            np.testing.assert_array_equal(r.stopped, r.admitted - r.reachable)
            np.testing.assert_array_equal(
                r.individual, r.admitted[:, SIZE == 1].sum(axis=1)
            )
            np.testing.assert_array_equal(
                r.individual_reachable, r.reachable[:, SIZE == 1].sum(axis=1)
            )
        return result

    def test_published_hand_checks_and_duplicate_matrices(self):
        grid, _, _, bits, caps = patches()
        t, u = calibrated(bits[[2, 0, 1]], paid())
        r = self.compare(
            grid,
            t,
            u,
            caps,
            np.tile(np.uint8([5, 2]), (5, 1)),
            np.array([1, 2, 0, 0, 0], dtype=">u4"),
        )
        np.testing.assert_array_equal(r.individual, [11072, 11072, 13156, 16372, 14896])
        self.assertEqual(r.individual.sum(), 66568)
        self.assertEqual(r.stopped.sum(), 0)

    def test_mixed_finish_retains_a_second_contact_and_paid_zero(self):
        grid = synthetic()
        t, u, caps, needs = inputs(grid)
        r = self.compare(grid, t, u, caps, needs, np.arange(len(grid)))
        # On the open grid two paths finish narrow and three finish wide.
        # Bodies 1 and 5 give identical first readings for all requests.
        k = [int(np.flatnonzero(MASKS == m)[0]) for m in (1, 16, 17)]
        np.testing.assert_array_equal(r.completed[0, k], [24, 36, 48])
        np.testing.assert_array_equal(r.stopped[0, k], np.array([24, 36, 48]) * 115)
        np.testing.assert_array_equal(
            r.cuts.stopped[0, k], np.array([24, 36, 48]) * 112
        )
        # Every cap on the second drawing is zero. Only the three probes
        # survive at 255. At 238 every request of one gives a paid zero.
        self.assertEqual(r.first[1, -1], 3 * 8)
        self.assertEqual(r.reachable[1, -1], 9 * 8)
        self.assertEqual(r.first[1, -2], 10 * 6)
        self.assertEqual(r.reachable[1, -2], 100 * 6)
        self.assertEqual(r.cuts.reachable[1, -2], 49 * 6)

    def test_every_field_including_rejected_contact(self):
        grid = synthetic()[1:2]
        t, u, caps, needs = inputs(grid)
        for data, ix in [
            (t, (0, 7, 111, 16)),
            (t, (0, 0, 0, 2)),
            *((u, (0, 0, 36, 81, k)) for k in range(4)),
            (caps, (0, 1, 6)),
            (needs, (0, 1)),
        ]:
            with self.subTest(field=ix):
                data[ix] ^= 1
                with self.assertRaises(ValueError):
                    check(grid, t, u, caps, needs, [0])
                data[ix] ^= 1

    def test_identical_positions_do_not_hide_a_different_index(self):
        grid = synthetic()[:2]
        t, u, caps, needs = inputs(grid)
        u[1, 6, 36, 81, 3] ^= 1
        with self.assertRaises(ValueError):
            check(grid, t, u, caps, needs, [0, 1])

    def test_invalid_inputs(self):
        grid = synthetic()
        t, u, caps, needs = inputs(grid)
        args = [grid, t, u, caps, needs, np.arange(3)]
        for j, wrong in [
            (0, grid.astype(float)),
            (1, t[0]),
            (2, u.astype(float)),
            (3, caps[:1]),
            (4, needs[:, :1]),
            (5, [0, -1, 1]),
            (5, [0, 1, 3]),
            (5, [0.0, 1.0, 2.0]),
            (5, [1, 2]),
        ]:
            with self.assertRaises(ValueError):
                check(*(args[:j] + [wrong] + args[j + 1 :]))
        for i, value in [(0, [2, 16]), (1, [0, 17]), (90, [2, 1]), (90, [5, 16])]:
            invalid = grid.copy()
            invalid[0, i] = value
            with self.assertRaises(ValueError):
                check(invalid, *args[1:])
