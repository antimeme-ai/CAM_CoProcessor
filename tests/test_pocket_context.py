from unittest import TestCase

import numpy as np
from numpy.testing import assert_allclose, assert_array_equal

from scripts.pockets.context import batch, context, draw, patch_indices
from scripts.pockets.data import Exposure, Key, Scale, Specimen


SCALE = Scale(Exposure.FULL, np.zeros(8), np.ones(8), 3., 2.)


def example():
    # Twenty sites at successive X. Process features make q visible for
    # auditing these synthetic examples. Positive and negative labels alternate.
    ids = np.arange(20)
    xyz = np.column_stack((ids.astype(float), np.zeros((len(ids), 2))))
    process = np.tile(ids[:, None], (1, 5))
    return Specimen(Key(1, 0, 1, 0), xyz, process, 2. * (ids + 1) * (-1.)**ids)


class Prefix(TestCase):
    def setUp(self):
        self.piece = example()
        self.tab = SCALE.public(self.piece)

    def test_paid_equal_distance_tie_and_permutation(self):
        a = context(self.tab, [4, 2], [6., -2.], SCALE)
        b = context(self.tab, [2, 4], [-2., 6.], SCALE)
        assert_array_equal(a, b)
        assert_allclose(a[3], [1, 2/16, 1, 2, 3, -1, 1, 1/3])
        assert_allclose(a[10], [1, 2/16, 1, 2, 3, 3, 3, 2])
        c = context(self.tab, [2, 4], [-2., 10.], SCALE)
        self.assertEqual(c[10, 5], 5.)
        self.assertEqual(c[3, 5], -1.)

    def test_rounded_colocated_sites_and_a_paid_zero(self):
        self.piece.xyz[:,0] /= 100
        scale = Scale(Exposure.COARSE, SCALE.center, SCALE.width, 1., 1.)
        tab = scale.public(self.piece)
        assert_array_equal(context(tab, [], [], scale), 0.)
        obs = context(tab, [4], [0.], scale)
        assert_array_equal(obs[0], [1, 1/16, 0, 0, 0, 0, 0, 0])
        tied = context(tab, [8, 2], [-3., 6.], scale)
        assert_array_equal(tied[10, 5:], [6., 6., 0.])
        assert_array_equal(patch_indices(tab, np.array([4]), np.array([[0, 2]])),
                           [[4, 1, 3, 5]])

    def test_invalid_prefix(self):
        for ids, y in [([1], []), ([2,2], [1.,2.]), ([-1], [1.]), ([20], [1.]),
                       ([.5], [1.]), ([True], [1.]), ([2], [np.nan])]:
            with self.assertRaises(ValueError):
                context(self.tab, ids, y, SCALE)

    def test_patch_is_query_first_and_skips_paid_neighbors(self):
        paid = np.array([[4, 6, 7], [16, 17, 18]])
        ids = patch_indices(self.tab, np.array([5, 19]), paid)
        assert_array_equal(ids, [[5, 3, 2, 8], [19, 15, 14, 13]])
        assert_array_equal(self.piece.y[ids[0]], [-12, -8, 6, 18])

    def test_same_draws_and_context_as_independent_single_query_oracle(self):
        train = [self.piece]
        samples = draw(train, 23, 3)
        rows = batch(train, SCALE, samples)
        self.assertEqual(rows.x.shape, (192, 8))
        self.assertEqual(set(samples.count), set(range(16)))
        for i, q in enumerate(samples.query):
            k = samples.count[i]
            prefix = samples.paid[i, :k]
            self.assertEqual(len(set([q,*prefix])), k+1)
            assert_array_equal(rows.x[i], self.tab.x[q])
            vals = self.piece.y[prefix]
            assert_array_equal(rows.context[i], context(self.tab, prefix, vals, SCALE)[q])
            others = [j for j in range(20) if j not in {q, *prefix}]
            neighbors = sorted(others, key=lambda j: (abs(j-q), j))[:3]
            assert_array_equal(rows.patch[i], self.piece.y[[q,*neighbors]] / 2)
        again = draw(train, 23, 3)
        for actual, expected in zip(samples, again, strict=True):
            assert_array_equal(actual, expected)
        with self.assertRaises(ValueError):
            draw([self.piece._replace(key=Key(2, 0, 1, 0))], 23, 3)

    def test_query_and_unseen_neighbors_cannot_affect_current_inputs(self):
        samples = draw([self.piece], 71, 1)
        old = batch([self.piece], SCALE, samples)
        self.piece.y[samples.query[0]] += 999
        new = batch([self.piece], SCALE, samples)
        assert_array_equal(new.x[0], old.x[0])
        assert_array_equal(new.context[0], old.context[0])
        self.assertNotEqual(new.patch[0, 0], old.patch[0, 0])

    def test_bad_draw_cannot_copy_a_hidden_target_or_skip_training_rows(self):
        train = [self.piece]
        valid = draw(train, 11, 1)
        j = np.flatnonzero(valid.count == 1)[0]
        q = valid.query[j]
        for field, column, value in [
            ("paid", 0, q), ("paid", 0, -1), ("paid", 1, 0), ("paid", 1, 21),
            ("query", None, 20), ("query", None, -1), ("count", None, 2),
            ("specimen", None, 1), ("specimen", None, -1),
        ]:
            with self.subTest(field=field, column=column, value=value):
                bad = getattr(valid, field).copy()
                bad[j if column is None else (j, column)] = value
                with self.assertRaises(ValueError):
                    batch(train, SCALE, valid._replace(**{field: bad}))
        with self.assertRaises(ValueError):
            draw(train * 2, 11, 1)
