"""Generated decimal-comma fixtures. No download or held-out measurements."""
from io import BytesIO
from unittest import TestCase
from zipfile import ZipFile

import numpy as np
from numpy.testing import assert_allclose, assert_array_equal

from scripts.pockets.data import (
    Exposure,
    Key,
    Specimen,
    fit_scale,
    from_archive,
    read_file,
    training_rows,
)

HEADER = (b"MeasuredDeviation;WidthOfCut;DepthOfCut;HeightAtTool;"
          b"MaterialRemovalRate;Feedrate;X;Y;Z")
STRAY = (b"MeasuredDeviation;WidthOfCut;DepthOfCut;MaterialRemovalRate;"
         b"NormalFeedDistance;Centroid_D1;Y;Z")


def payload(n, stray=False, reverse=False):
    rows = [f"-2,75E-3;1;2;3;4;5;{i};0,25;5".encode() for i in range(n)]
    if reverse:
        rows.reverse()
    return b"\r\n".join([HEADER] + [STRAY] * stray + rows) + b"\r\n"


def fixture(omit=(), corrupt_b=False):
    dest = BytesIO()
    with ZipFile(dest, "w") as archive:
        for family in "BA":
            for with_comp, condition in enumerate(("no", "with")):
                for sample in range(1, 10 if (family, with_comp) == ("A", 0) else 4):
                    for systematic, selection in enumerate(("Random", "Systematic")):
                        k = (family, with_comp, sample, systematic)
                        if k == omit or (family == "B" and systematic):
                            continue
                        n = 100 if family == "A" and not with_comp else 200
                        if systematic:
                            n = 188 if (with_comp, sample) in ((0, 6), (1, 2)) else 189
                        data = payload(n, k == ("A", 0, 1, 1), reverse=True)
                        name = f"Pocket {family} - {condition} compensation/Sample {sample} {selection} Selection.csv"
                        archive.writestr(name, b"unopened" if family == "B" and corrupt_b else data)
    dest.seek(0)
    return dest


def synthetic(n, distance, level, k=1):
    xyz = np.zeros((n, 3))
    xyz[:, 0] = np.arange(n) * distance
    return Specimen(Key(1, 0, k, 0), xyz, np.full((n, 5), float(level)), np.full(n, float(level)))


class Reader(TestCase):
    def test_numeric_coordinates_define_order_and_preserve_signed_units(self):
        k = Key(1, 0, 2, 0)
        left = read_file(k, payload(100))
        right = read_file(k, payload(100, reverse=True))
        assert_array_equal(right.xyz, left.xyz)
        assert_array_equal(right.xyz[11], [11, .25, 5])
        assert_array_equal(right.process[17], [1, 2, 3, 4, 5])
        assert_allclose(right.y, -2.75)
        self.assertEqual(right.key, k)

    def test_header_exception_is_exact_and_local(self):
        k = Key(1, 0, 1, 1)
        good = payload(189, True)
        self.assertEqual(len(read_file(k, good).y), 189)
        for data in (payload(189), good.replace(STRAY, HEADER), good.replace(STRAY, STRAY+b";")):
            with self.assertRaises(ValueError):
                read_file(k, data)
        with self.assertRaises(ValueError):
            read_file(Key(1, 0, 2, 1), good)

    def test_reject_renamed_columns_duplicate_sites_nonnumbers_and_wrong_counts(self):
        k = Key(1, 0, 1, 0)
        good = payload(100)
        for data in (good.replace(b"X;Y", b"Y;X"), good.replace(b";99;0,25", b";98;0,25"),
                     good.replace(b"2,75", b"2.75"), good.replace(b"2,75E-3", b"Inf"),
                     good.replace(b"2,75E-3", b"1E999"), payload(99), payload(101)):
            with self.assertRaises(ValueError):
                read_file(k, data)

    def test_split_is_by_specimen_and_dev_never_reads_b(self):
        train, test = from_archive(fixture(corrupt_b=True), dev=True)
        self.assertEqual([s.key for s in test], [Key(1, 0, k, 0) for k in (7, 8, 9)])
        self.assertEqual(sum(len(s.y) for s in train), 1200)
        self.assertFalse({s.key for s in train} & {s.key for s in test})
        train, test = from_archive(fixture())
        self.assertEqual((len(train), len(test)), (12, 6))
        self.assertEqual(sum(len(s.y) for s in train), 1500)
        self.assertTrue(all(s.key.systematic == 0 for s in train + test))
        self.assertTrue(all(s.key.family == 2 for s in test))
        with self.assertRaises(ValueError):
            from_archive(fixture(corrupt_b=True))
        with self.assertRaises(ValueError):
            from_archive(fixture(omit=("A", 1, 2, 1)))
        with self.assertRaises(ValueError):
            fit_scale(train + test, Exposure.FULL)

    def test_public_arrays_are_owned_readonly_and_value_independent(self):
        first = synthetic(3, 1., 1.)
        second = synthetic(3, 1., -8., 2)
        scale = fit_scale([first], Exposure.FULL)
        second.process[:] = first.process
        left, right = scale.public(first), scale.public(second)
        for a,b in zip(left, right, strict=True):
            self.assertTrue(a.flags.owndata)
            self.assertFalse(a.flags.writeable)
            self.assertIsNone(a.base)
            self.assertFalse(np.shares_memory(a, first.y))
            assert_array_equal(a, b)
        self.assertEqual(len(left), 4)

    def test_specimen_weights_centers_rms_and_median_of_spacings(self):
        train = [synthetic(2, 2., 1.), synthetic(4, 6., 3., 2)]
        scale = fit_scale(train, Exposure.FULL)
        x, y, w = training_rows(train, scale)
        self.assertAlmostEqual(scale.rms, np.sqrt(5))
        self.assertEqual(scale.length, 12.)
        assert_allclose(w, [.25, .25, .125, .125, .125, .125])
        assert_array_equal(y, [1, 1, 3, 3, 3, 3])
        assert_allclose(x[:, 0], np.array([-1, 1, -9, -3, 3, 9]) / np.sqrt(23))
        assert_array_equal(x[:, 3], [-1, -1, 1, 1, 1, 1])
        assert_array_equal(x[:, 1:3], 0.)
        xyz = fit_scale(train, Exposure.XYZ).public(train[0])
        self.assertEqual(xyz.x.shape, (2, 3))

    def test_round_before_centering_keep_colliding_sites_and_ties_to_even(self):
        s = synthetic(5, .5, 0.)
        scale = fit_scale([s], Exposure.COARSE)
        public = scale.public(s)
        assert_array_equal(public.xyz[:, 0], [0,0,1,2,2])
        self.assertEqual(public.distances[0, 1], 0.)
        self.assertEqual(public.squared[0, 4], 4.)
        self.assertEqual((scale.length, scale.rms), (1., 1.))
        assert_allclose(public.x[:,0], np.array([-1,-1,0,1,1])/np.sqrt(.8))
        self.assertEqual(public.x.shape, (5,8))

    def test_constant_float_axes_do_not_encode_specimen_size(self):
        parts = [synthetic(100, 1., 1.), synthetic(200, 1., 1., 2)]
        for s in parts:
            s.xyz[:, 2] = .1
        scale = fit_scale(parts, Exposure.FULL)
        self.assertEqual(scale.width[2], 1.)
        for s in parts:
            assert_array_equal(scale.public(s).x[:, 2], 0.)
