"""A crossed receipt still has its own west and a distinct source."""

import unittest
from itertools import permutations, product
from unittest.mock import patch

import numpy as np

from scripts.campaign import crossing
from scripts.campaign.streams import Purpose, stream


def possible(w):
    a, b = [np.flatnonzero(w.ravel() == k).tolist() for k in (2, 3)]
    for x in permutations(a):
        for y in permutations(b):
            sources = [{i} for i in range(len(w))]
            ok = True
            for dst, src in zip(a + b, x + y, strict=True):
                if src // 4 in sources[dst // 4]:
                    ok = False
                    break
                sources[dst // 4].add(src // 4)
            if ok:
                return True
    return False


def verify(w, idx):
    if idx.shape != w.shape or idx.dtype.kind not in "iu":
        raise ValueError("invalid permutation")
    np.testing.assert_array_equal(np.sort(idx.ravel()), np.arange(w.size))
    np.testing.assert_array_equal(w.ravel()[idx], w)
    for i, recipients in enumerate(idx):
        seen = {i}
        for j, donor in enumerate(recipients):
            if w[i, j] == 1:
                if donor != 4 * i + j:
                    raise ValueError("a failed opening moved")
            else:
                if donor // 4 in seen:
                    raise ValueError("self or repeated donation")
                seen.add(donor // 4)


class Crossing(unittest.TestCase):
    def test_all_small_feasibility_patterns(self):
        digits = [
            [2] * i + [3] * j + [1] * (4 - i - j)
            for i in range(3)
            for j in range(3 - i)
        ]
        for grp in product(digits, repeat=3):
            w = np.array(grp, np.uint8)
            rng = stream(Purpose.CROSS, 0, 1, 3)
            if possible(w):
                verify(w, crossing.assign(w, rng))
            else:
                with self.assertRaises(ValueError):
                    crossing.assign(w, rng)

    def test_never_two_donations_even_if_different_types(self):
        # A derangement can preserve the west, yet repeat a source
        # on two pieces in every campaign.
        w = np.tile([2, 3, 1, 1], (8, 1))
        bad = np.arange(w.size).reshape(w.shape)
        bad[:, :2] = np.roll(bad[:, :2], 1, axis=0)
        with self.assertRaises(ValueError):
            crossing.check(w, bad)
        for k in range(16):
            idx = crossing.assign(w, stream(Purpose.CROSS, 0, 1, k))
            verify(w, idx)
        with self.assertRaises(ValueError):
            crossing.assign(w[:2], stream(Purpose.CROSS, 0, 0, 0))

    def test_dense_and_rare_types_preserve_every_purchased_position(self):
        rng = np.random.default_rng(6004)
        w = rng.choice([1, 2, 3], size=(9, 512, 4), p=[0.2, 0.4, 0.4])
        w[0] = 2
        w[0, 0:4, :2] = 3
        w[1:3] = 3
        w[1, :2, 0] = 2
        n = rng.integers(1, 4, size=w.shape) * (w > 1)
        data = np.stack((w, n), axis=-1).astype(np.uint8)
        ids = np.array([[0, 1, i // 3, i % 3] for i in range(9)])
        out, idx = crossing.full(data, ids)
        changed = data.copy()
        changed[..., 1] = np.where(w > 1, 1 + (n % 3), 0)
        _, again = crossing.full(changed[::-1], ids[::-1])
        np.testing.assert_array_equal(again[::-1], idx)
        np.testing.assert_array_equal(out[..., 0], w)
        for j in range(len(w)):
            verify(w[j], idx[j])
            np.testing.assert_array_equal(out[j], data[j].reshape(-1, 2)[idx[j]])
            for kind in (2, 3):
                np.testing.assert_array_equal(
                    np.bincount(out[j, ..., 1][w[j] == kind]),
                    np.bincount(n[j][w[j] == kind]),
                )
        self.assertFalse(np.array_equal(idx[0], idx[1]))
        data[4, 0, 1] = [3, 0]
        with self.assertRaises(ValueError):
            crossing.full(data, ids)

    def test_larger_type_repair_sees_a_later_rare_type_column(self):
        w = np.full((17, 4), 2)
        w[:2, 3] = 3
        idx = crossing.assign(w, np.random.default_rng(3))
        verify(w, idx)

    def test_quick_rejection_when_four_recipients_need_more_than_their_sources(self):
        # The four full recipients can receive at most 12 of these grades
        # from one another plus the two available elsewhere.
        w = np.array([[2] * 4] * 5 + [[3] * 4] * 4 + [[3, 1, 1, 1]] * 2)
        with (
            patch.object(
                crossing, "_small", side_effect=AssertionError("avoidable search")
            ),
            self.assertRaises(ValueError),
        ):
            crossing.assign(w, np.random.default_rng(42))

        # The union may also fail despite adequate counts separately.
        combined = np.array(
            [[3, 3, 3, 1], [2, 3, 3, 3], [2, 3, 3, 3], [2, 2, 3, 3], [2, 2, 3, 3]]
        )
        with (
            patch.object(
                crossing, "_small", side_effect=AssertionError("avoidable search")
            ),
            self.assertRaises(ValueError),
        ):
            crossing.assign(combined, np.random.default_rng(16))

    def test_degree_bounds_can_miss_a_cross_type_obstruction(self):
        # The type-3 triangle must reuse an edge required by type 2.
        counts = [(0, 1), (1, 1), (2, 0), (2, 0), (3, 1)]
        w = np.array([[2] * a + [3] * b + [1] * (4 - a - b) for a, b in counts])
        with self.assertRaisesRegex(ValueError, "infeasible assignment"):
            crossing.assign(w, np.random.default_rng(16))
