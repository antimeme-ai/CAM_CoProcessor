"""Acquisition and model archives must stay tied to their numerical inputs."""

import unittest
from pathlib import Path
from tempfile import TemporaryDirectory

import numpy as np

from scripts.campaign import bridge, records
from scripts.campaign.registry import Arm, Model


def small_data(n=512):
    profiles = np.random.default_rng(128).integers(0, 25, (n, 4), dtype=np.uint8)
    return np.stack([bridge.collect(profiles, j)[0] for j in range(1, 6)])[:, None]


class Jobs(unittest.TestCase):
    def test_exact_seed_addresses_and_increasing_budgets(self):
        for panel, total in [(0, 6), (1, 48), (2, 2)]:
            # Numeric job headers only, without drawing any task.
            jobs = records.jobs(panel)
            self.assertEqual(len(jobs), total)
            for n in {job.n for job in jobs}:
                ids = np.vstack([job.ids for job in jobs if job.n == n])
                expected = np.array(
                    [
                        [int(panel == 1), *v]
                        for v in np.ndindex(
                            2, (12, 96, 1)[panel], 3 if panel != 2 else 1
                        )
                    ]
                )
                np.testing.assert_array_equal(ids, expected)
        self.assertEqual({j.n for j in records.jobs(2)}, {512})
        for panel, n, i in [
            (2, 64, 0),
            (1, 512, 16),
            (2, 512, 2),
            (0, 128, 0),
            (5, 512, 0),
        ]:
            with self.assertRaises(ValueError):
                records.Job(panel, n, i)

    def test_reject_ambiguous_or_damaged_records(self):
        a = np.arange(6, dtype=np.uint8).reshape((2, 3))
        b = np.arange(9, dtype=np.float64)
        self.assertFalse(np.array_equal(records.stamp(a, b), records.stamp(b, a)))
        self.assertFalse(
            np.array_equal(records.stamp(a, b), records.stamp(a.ravel(), b))
        )
        self.assertFalse(
            np.array_equal(records.stamp(a), records.stamp(a.view(np.int8)))
        )
        np.testing.assert_array_equal(
            records.stamp(a), records.stamp(np.asfortranarray(a))
        )
        with TemporaryDirectory() as root:
            file = Path(root) / "1.npz"
            records.write(file, a, b)
            x, y = records.read(file, 2)
            np.testing.assert_array_equal(x, a)
            np.testing.assert_array_equal(y, b)
            with self.assertRaises(FileExistsError):
                records.write(file, a, b)
            with self.assertRaises(ValueError):
                records.read(file, 1)
            with self.assertRaises(ValueError):
                records.write(Path(root) / "2.npz", np.array([object()]))
            # New external arrays need numeric type and the embedded
            # digest, even when the file is a well-formed NumPy archive.
            np.savez(file, a, b + 1, records.stamp(a, b))
            with self.assertRaises(ValueError):
                records.read(file, 2)

    @unittest.skipUnless(
        Path("target/release/cam-campaign").is_file(), "build cam-campaign"
    )
    def test_receipt_identity_and_new_budget(self):
        job, other = records.jobs(2)
        original = small_data()
        got = records.Paid.create(job, original)
        with TemporaryDirectory() as root:
            path = Path(root) / "1.npz"
            got.save(path)
            clean = records.Paid.open(path, job)
            np.testing.assert_array_equal(clean.full, original[0])
            self.assertEqual(clean.source(6).shape, original[0].shape)
            self.assertTrue((clean.source(6) != original[0]).any())
            np.testing.assert_array_equal(clean.source(6)[..., 0], clean.full[..., 0])
            with self.assertRaises(ValueError):
                records.Paid.open(path, other)
            with self.assertRaises(ValueError):
                records.Paid.create(job, original[:, :, :-1])
            mixed = original.copy()
            mixed[3] = mixed[3, :, ::-1]
            with self.assertRaises(ValueError):
                records.Paid.create(job, mixed)
            changed = original.copy()
            p = changed[1, ..., 1]
            idx = tuple(np.argwhere(p >= 2)[0])
            p[idx] = 5 - int(p[idx])
            with self.assertRaises(ValueError):
                records.Paid.create(job, changed)
            with self.assertRaises(ValueError):
                clean.source(0)
            clean.donors[0, 0] = clean.donors[0, 1]
            with self.assertRaises(ValueError):
                clean.validate()

    @unittest.skipUnless(
        Path("target/release/cam-campaign").is_file(), "build cam-campaign"
    )
    def test_model_bound_to_the_actual_source_and_task(self):
        a, b = records.jobs(2)
        data = small_data()
        same = records.Paid.create(a, data)
        other = records.Paid.create(b, data)
        shifted = records.Paid.create(a, data[:, :, ::-1])
        m = Model(Arm.UPDATE)
        one = np.full((1, 84, 2, 3), 1 / 3)
        row = records.Fit.plain(one)
        with TemporaryDirectory() as root:
            path = Path(root) / "5.npz"
            row.save(path, same, m)
            x = records.Fit.open(path, same, m)
            np.testing.assert_array_equal(x.out, one)
            np.testing.assert_array_equal(x.valid, [True])
            for inputs, method in [
                (other, m),
                (shifted, m),
                (same, Model(Arm.UPDATE, 6)),
                (same, Model(Arm.BACKOFF_ONE)),
            ]:
                with self.assertRaises(ValueError):
                    records.Fit.open(path, inputs, method)
            for invalid in [
                np.ones((2, 84, 2, 3)),
                one[:, :, 0],
                one.astype(np.float32),
                one * np.nan,
            ]:
                with self.assertRaises(ValueError):
                    records.Fit.plain(invalid).validate(same, m)
