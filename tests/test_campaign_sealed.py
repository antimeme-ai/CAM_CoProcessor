"""Hold the estimator, its policy, survey and billed work to the same campaign."""

import os
import unittest
from pathlib import Path
from unittest.mock import patch

import numpy as np

from scripts.campaign import records, registry, sealed
from tests.test_campaign_records import small_data


class Axes(unittest.TestCase):
    def test_numeric_columns_keep_log_and_start_identities(self):
        for size in (64, 512, 4096):
            axis = sealed.axis(size)
            expected = 181 if size == 512 else 125
            self.assertEqual(len(axis), expected)
            self.assertEqual(len(set(axis)), expected)
            self.assertEqual(sorted(axis), list(axis))
            for method in registry.methods(size):
                ids = sealed.where(size, method)
                self.assertEqual(len(ids), method.model.starts)
                self.assertEqual(
                    [axis[i] for i in ids], [(method.key, j) for j in range(len(ids))]
                )

    @unittest.skipUnless(
        Path("target/release/cam-campaign").is_file(), "build cam-campaign"
    )
    def test_indicator_comes_from_an_ordered_opening_and_actual_singleton(self):
        log = small_data()
        trials = sealed.triggers(log)
        self.assertEqual(trials.shape, (1, 6, 2, 27, 4))
        expected = np.zeros_like(trials)
        for i, row in enumerate(log[0, 0]):
            for side, w in enumerate((2, 3)):
                if (
                    np.count_nonzero(row[:, 0] == w) != 3
                    or np.count_nonzero(row[:, 0] == 5 - w) != 1
                ):
                    continue
                extra = np.flatnonzero(row[:, 0] != w)[0]
                a, b, c = row[row[:, 0] == w, 1] - 1
                for rule in range(6):
                    grade = log[rule - 1, 0, i, extra, 1] if rule else 0
                    expected[0, rule, side, 9 * a + 3 * b + c, grade] += 1
        self.assertGreater(expected.sum(), 0)
        self.assertEqual(int(expected.sum()), 6 * 37)
        np.testing.assert_array_equal(trials, expected)
        np.testing.assert_array_equal(trials[:, 2, ..., 1:].sum(), 0)


EXAMPLE = os.environ.get("CAM_CAMPAIGN_SMALL")


@unittest.skipUnless(EXAMPLE, "specify the small release root")
class Envelope(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.root = Path(EXAMPLE)
        cls.job = records.jobs(2)[0]
        cls.seal = sealed.Ledger.open(cls.root / "issued", 2)
        cls.saved = sealed.Saved.open(
            cls.root / "fits", cls.root / "issued", cls.job, cls.seal
        )
        cls.env = sealed.observed(cls.root / "work", cls.saved.paid)

    def test_unrelated_release_or_stale_ledger_is_rejected(self):
        with self.assertRaises(ValueError):
            sealed.Ledger.open(self.root / "issued", 0)
        with self.assertRaises(ValueError):
            sealed.Ledger.open(self.root / "issued", 2, "00" * 32)
        with (
            patch.object(Path, "read_text", return_value="\n"),
            self.assertRaises(ValueError),
        ):
            sealed.Ledger.open(self.root / "issued", 2)
        seal = sealed.Ledger.open(self.root / "issued", 2)
        seal.digests[0, 1] ^= 1
        with self.assertRaises(ValueError):
            sealed.Saved.open(self.root / "fits", self.root / "issued", self.job, seal)

    def test_every_alias_and_repetition_survives_without_refitting(self):
        with patch(
            "scripts.campaign.fitting.Batch.classical",
            side_effect=AssertionError("refit"),
        ):
            saved = sealed.Saved.open(
                self.root / "fits", self.root / "issued", self.job, self.seal
            )
        self.assertEqual(saved.codes.shape, (1, 2, 181, 285))
        for a, b in [(3410, 3910), (3511, 4011)]:
            indices = np.array(sealed.axis(512))[:, 0]
            np.testing.assert_array_equal(
                saved.codes[:, :, indices == a], saved.codes[:, :, indices == b]
            )
        self.assertTrue(saved.valid.all())
        for x in registry.methods(512):
            if x.model.arm >= 10:
                m = x.model.base
                i = registry.versions(m, 512).index(x)
                ids = sealed.where(512, x)
                q = self.saved.packets[m].actions[:, :, i].swapaxes(0, 1)
                np.testing.assert_array_equal(saved.codes[0][:, ids], q)
        self.assertEqual(self.env.totals.shape, (1, 6, 6))
        self.assertEqual(self.env.triples.shape, (1, 6, 2, 27, 4))
        self.assertTrue(np.all(self.env.totals[0, :, 3] == self.env.totals[0, 0, 4]))
        self.assertTrue(self.env.totals[0, 1, 2] > self.env.totals[0, 2, 2])
        self.assertEqual(self.env.totals[0, 0, 2], 4 * 512)

    def test_corrupted_environment_rejected_even_with_plausible_counts(self):
        read = np.load
        for name in ("laws.npy", "profiles.npy", "0.npy", "1.npy", "4.npy"):

            def change(path, *args, name=name, **kw):
                data = read(path, *args, **kw)
                if Path(path).name == name:
                    data = data.copy()
                    data.flat[0] ^= 1
                return data

            with patch("numpy.load", side_effect=change), self.assertRaises(ValueError):
                sealed.observed(self.root / "work", self.saved.paid)
        other = records.Paid.create(records.jobs(2)[1], self.saved.paid.log)
        with self.assertRaises(ValueError):
            sealed.observed(self.root / "work", other)

    def test_paid_inputs_in_acquisition_must_be_the_ones_used(self):
        read = np.load
        for rule in range(6):

            def change(path, *args, rule=rule, **kw):
                x = read(path, *args, **kw)
                if Path(path).parts[-2:] == ("paid", f"{rule}.npy"):
                    x = x.copy()
                    x[0, 0, 0, [0, 1]] = x[0, 0, 0, [1, 0]]
                return x

            with (
                self.subTest(rule=rule),
                patch("numpy.load", side_effect=change),
                self.assertRaises(ValueError),
            ):
                sealed.observed(self.root / "work", self.saved.paid)
