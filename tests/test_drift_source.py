"""Exercise physical access with synthetic Parquet records and two pilot windows."""

import importlib.util
import os
import unittest
from calendar import timegm
from itertools import pairwise
from unittest.mock import patch

import numpy as np

from scripts.drift import chord, clock, source
from tests.test_drift_chord import P, laser, plate


def sample_book():
    months = (202311, 202311, 202312, 202312, 202407, 202407, 202407)
    labels = tuple(
        clock.Label(
            str(i + 1),
            timegm((m // 100, m % 100, 23 if m == 202311 else 1, 0, i, 0)) * clock.SEC,
            m,
        )
        for i, m in enumerate(months)
    )
    return clock.Inventory(
        labels, labels, tuple(j.stamp for j in labels), clock.schedule(labels)
    )


ARROW = importlib.util.find_spec("pyarrow") is not None


@unittest.skipUnless(ARROW, "install PyArrow for the Parquet adapter")
class Fake(unittest.TestCase):
    def setUp(self):
        import pyarrow as pa
        import pyarrow.parquet as pq

        h = laser(36)
        values = np.concatenate((h.nominal, h.xyz, h.cov.reshape(36, 9)), axis=1)
        self.track = pa.Table.from_arrays(
            [
                pa.array(h.stamps, type=pa.timestamp("ns")),
                *[pa.array(x) for x in values.T],
            ],
            names=list(source.TRACK),
        )
        self.plate = pa.Table.from_arrays(
            [
                pa.array(list(range(25)), type=pa.timestamp("ns")),
                *[pa.array(col) for col in plate()[P].T],
            ],
            names=list(source.SCAN),
        )
        self.reference = pa.Table.from_arrays(
            [pa.array(col) for col in plate().T], names=["X", "Y", "Z"]
        )
        self.logs = []

        def read(is_plate, name):
            self.logs.append((is_plate, name))
            b = pa.BufferOutputStream()
            t = (
                (self.reference if name == clock.REFERENCE else self.plate)
                if is_plate
                else self.track
            )
            pq.write_table(t, b, row_group_size=4)
            return b.getvalue().to_pybytes()

        self.reader = read
        self.view = source.Archive(source.Scope.ISSUE, sample_book(), self.reader)

    def test_pilot_windows(self):
        for y, m, d in [(2023, 11, 22), (2024, 6, 4), (2024, 6, 7)]:
            labels = tuple(
                clock.Label(str(i), timegm((y, m, d, 0, i, 0)) * clock.SEC, y * 100 + m)
                for i in [1, 2]
            )
            catalog = clock.Inventory(
                labels, labels, tuple(j.stamp for j in labels), clock.schedule(labels)
            )
            pilot = source.Archive(source.Scope.PILOT, catalog, self.reader)
            with self.assertRaises(PermissionError):
                pilot.tracker(1, True)
            with self.assertRaises(PermissionError):
                pilot.tracker_time(2, 1)
            with self.assertRaises(PermissionError):
                pilot.scan(1)
            with self.assertRaises(PermissionError):
                pilot.scan_time(1)
            self.assertEqual(self.logs, [])

    def test_july_barrier(self):
        for ix, n in (
            (6, 11),
            (5, 36),
            (5, 12),
            (7, 11),
            (1, 11),
            (0, 1),
            (3, 1),
            (-1, 1),
        ):
            with self.assertRaises(PermissionError):
                self.view.tracker_time(ix, n)
        for ix, upper in ((6, False), (6, True), (5, True), (7, False)):
            with self.assertRaises(PermissionError):
                self.view.tracker(ix, upper)
        self.assertEqual(self.logs, [])
        records = []
        import pyarrow.parquet as pq

        original = pq.ParquetFile.iter_batches

        def spy(f, **kw):
            records.append((kw["batch_size"], tuple(kw["columns"])))
            return original(f, **kw)

        with patch.object(pq.ParquetFile, "iter_batches", spy):
            self.assertEqual(self.view.tracker_time(6, 1), (0,))
            self.assertEqual(records, [(1, ("time",))])
            self.assertEqual(self.logs, [(False, "6")])
            self.assertEqual(self.view.tracker_time(5, 11), tuple(range(11)))
            self.assertTrue(self.view.tracker(5).valid)
            self.assertIsNone(self.view.tracker(5).variance)
        # No upper samples, covariance, or coordinates from the template.
        self.assertTrue(all(length <= 11 for length, _ in records))
        self.assertTrue(all("covariance_0" not in names for _, names in records))
        self.assertIn((11, source.TRACK[1:4]), records)
        self.assertIn((11, source.TRACK[:7]), records)

    def test_development_only_allows_the_trigger(self):
        labels = tuple(clock.Label(str(i), i * clock.SEC, 202406) for i in [1, 2])
        book = clock.Inventory(
            labels, labels, tuple(j.stamp for j in labels), clock.schedule(labels)
        )
        earlier = source.Archive(source.Scope.EARLIER, book, self.reader)
        self.assertEqual(earlier.tracker_time(2, 1), (0,))
        self.logs.clear()
        with self.assertRaises(PermissionError):
            earlier.tracker_time(2, 11)
        with self.assertRaises(PermissionError):
            earlier.tracker(2)
        self.assertEqual(self.logs, [])

    def test_other_scopes(self):
        for scope in (source.Scope.PILOT, source.Scope.EARLIER):
            archive = source.Archive(scope, sample_book(), self.reader)
            with self.assertRaises(PermissionError):
                archive.tracker_time(5, 1)
            with self.assertRaises(PermissionError):
                archive.scan(5)
            with self.assertRaises(PermissionError):
                archive.scan_time(5)
            with self.assertRaises(PermissionError):
                archive.tracker(5)
            self.assertTrue(archive.tracker(2).valid)
            if scope == source.Scope.PILOT:
                with self.assertRaises(PermissionError):
                    archive.tracker(3)
                self.assertTrue(archive.tracker(1, True).valid)
            else:
                with self.assertRaises(PermissionError):
                    archive.tracker(2, True)
                self.assertTrue(archive.tracker(3).valid)
        after = source.Archive(source.Scope.SCORE, sample_book(), self.reader)
        self.assertAlmostEqual(after.tracker(6, True).ppm, 4.0, places=7)
        self.assertIsNotNone(after.tracker(6, True).variance)

    def test_absent_not_zero(self):
        import pyarrow as pa

        for bad in [None, -(2**63)]:
            times = pa.array([bad, *range(1, 36)], type=pa.timestamp("ns"))
            self.track = self.track.set_column(0, "time", times)
            self.assertEqual(self.view.tracker_time(6, 1), (None,))
            self.assertEqual(self.view.tracker(5).code, chord.Status.TIME)
        times = pa.array(list(range(36)), type=pa.timestamp("us"))
        self.track = self.track.set_column(0, "time", times)
        self.assertEqual(self.view.tracker_time(6, 1), ())
        self.assertEqual(self.view.tracker(5).code, chord.Status.LAYOUT)

    def test_column_identity(self):
        import pyarrow as pa

        self.track = self.track.rename_columns(
            [*source.TRACK[:5], source.TRACK[6], source.TRACK[5], *source.TRACK[7:]]
        )
        self.assertEqual(self.view.tracker_time(6, 1), (0,))
        self.assertEqual(self.view.tracker(5).code, chord.Status.LAYOUT)
        self.plate = self.plate.rename_columns(
            ["time", "Touch_Point_7", "Touch_Point_6", "Touch_Point_8"]
        )
        self.assertEqual(len(self.view.scan_time(5)), 25)
        self.assertEqual(self.view.scan(5).code, chord.Status.LAYOUT)
        self.plate = self.plate.rename_columns(list(source.SCAN))
        self.assertTrue(self.view.scan(5).valid)
        self.plate = pa.concat_tables([self.plate, self.plate.slice(0, 1)])
        self.assertEqual(len(self.view.scan_time(5)), 26)
        self.assertEqual(self.view.scan(5).code, chord.Status.LAYOUT)

    def test_missing_covariance(self):
        self.track = self.track.select(list(source.TRACK[:7]))
        after = source.Archive(source.Scope.SCORE, sample_book(), self.reader)
        self.assertTrue(after.tracker(6, True).valid)
        self.assertIsNone(after.tracker(6, True).variance)

    def test_no_hidden_invalidation(self):
        import pyarrow as pa

        x = self.track.column(4).to_numpy().copy()
        x[35] = np.nan
        self.track = self.track.set_column(4, "actual_x", pa.array(x))
        self.assertTrue(self.view.tracker(5).valid)
        after = source.Archive(source.Scope.SCORE, sample_book(), self.reader)
        self.assertEqual(after.tracker(6, True).code, chord.Status.COORDINATE)


@unittest.skipUnless(ARROW and os.environ.get("CAM_DRIFT"), "original pilot only")
class Pilot(unittest.TestCase):
    def test_previously_opened_cases(self):
        with source.opened(source.Scope.PILOT) as data:
            # Even without a guard, this generator requests only observed dates.
            visits = [v for v in data.book.visits if v.month in (202311, 202406)]
            stream = list(clock.events(data, visits))
            self.assertEqual(len(stream), 64)
            examples = []
            scans = set()
            widths = [[], []]
            for a, b in pairwise(stream):
                if not b.visit.order % 2:
                    continue
                args = (data, data.book.stems, a, b)
                frame = clock.access(*args, clock.SETTINGS[0])
                self.assertTrue(frame.possible)
                plates = [data.scan(x.scan) for x in (frame.before, frame.after)]
                for response in plates:
                    self.assertTrue(response.stable)
                    self.assertGreater(response.margin, 0.0259)
                    self.assertLess(response.rms, 0.0097)
                for x in (frame.before, frame.after):
                    scans.add(x.scan)
                    self.assertTrue(735.7 < x.ages[2] / clock.SEC < 737.9)
                tracker = []
                for upper in (False, True):
                    p = [data.tracker(t.visit.index, upper) for t in (a, b)]
                    self.assertTrue(all(x.valid for x in p))
                    widths[int(upper)].append(chord.scale(*p))
                    tracker.append(p[1].ppm - p[0].ppm)
                examples.append(
                    (
                        plates[1].ppm - plates[0].ppm,
                        tracker[0],
                        b.since,
                        clock.access(*args, clock.SETTINGS[7]).possible,
                    )
                )
            self.assertEqual(len(scans), 62)
            self.assertEqual(len(examples), 31)
            for x, lower, upper in zip(
                widths, (0.554, 1.154), (1.784, 4.342), strict=True
            ):
                self.assertAlmostEqual(min(x), lower, places=3)
                self.assertAlmostEqual(max(x), upper, places=3)
            x, y, counter, ready = np.asarray(examples).T
            slope = x[:22] @ y[:22] / (x[:22] @ x[:22])
            self.assertAlmostEqual(slope, -0.408713, places=6)
            x, y = x[22:], abs(y[22:])
            self.assertEqual(list(np.flatnonzero(ready[22:]) + 1), [2, 6, 8])
            self.assertEqual(
                list(np.flatnonzero(counter[22:] < 3) + 1), [1, 2, 3, 6, 7, 8]
            )
            direct = np.where(abs(x) > 3, 3.0, y)
            self.assertAlmostEqual(direct.mean() + 0.25, 2.624935, places=6)
            self.assertAlmostEqual(
                np.where(counter[22:] < 3, 3.0, y).mean(), 2.233, places=3
            )
            self.assertAlmostEqual(
                np.where(ready[22:], direct + 0.25, 3.0).mean(), 3.026093, places=6
            )
