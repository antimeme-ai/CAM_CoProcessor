"""A complete evaluation with objective checks using a separate tuning record."""

import os
import unittest
from dataclasses import replace
from pathlib import Path
from tempfile import TemporaryDirectory
from unittest.mock import patch

import numpy as np

from scripts.campaign import evaluate, records, registry, sealed
from scripts.campaign.issue import View
from scripts.campaign.registry import Arm, Model
from scripts.campaign.scores import Metric as M

EXAMPLE = os.environ.get("CAM_CAMPAIGN_SMALL")
DEV = os.environ.get("CAM_CAMPAIGN_DEV")


@unittest.skipUnless(EXAMPLE, "specify a small release")
class Issued(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        p = Path(EXAMPLE)
        cls.job = records.jobs(2)[0]
        cls.seal = sealed.Ledger.open(p / "issued", 2)
        cls.paths = (p / "work", p / "fits", p / "issued")
        with patch(
            "scripts.campaign.fitting.Batch.classical",
            side_effect=AssertionError("refit"),
        ):
            cls.sheet = evaluate.block(cls.job, *cls.paths, cls.seal)

    def test_account_numbers_and_all_prices(self):
        x = self.sheet
        self.assertEqual(x.half.shape, (1, 2, 2, 181))
        self.assertEqual(x.value.shape, (1, 2, 2, 181, len(M)))
        self.assertEqual(x.change.shape, (1, 2, 2, 181, 6))
        self.assertEqual(x.reprice.shape, (1, 2, 181, 6))
        self.assertEqual(x.unique.shape, (1, 2))
        self.assertTrue(np.all(x.unique > 1))
        z = x.value[0]
        np.testing.assert_equal(z[:, :, 0, M.NET], [[66.8] * 2, [64.8] * 2])
        for k in (0, 1):
            np.testing.assert_equal(z[k, 0, 4, M.LOSS1 : M.LATCH + 1], 0)
            np.testing.assert_equal(z[k, 1, 8, M.LOSS1 : M.LATCH + 1], 0)
            np.testing.assert_allclose(z[k, :, :, M.REACH1], 0.0256)
            self.assertAlmostEqual(z[k, 0, 3, M.DRIFT], 0)
            intact, erase = (
                sealed.where(512, Model(Arm.JEPA7).method(v))[0]
                for v in (View.SHARED, View.ERASE)
            )
            np.testing.assert_allclose(
                z[k, :, intact, M.MARGINAL_ERROR], z[k, :, erase, M.MARGINAL_ERROR]
            )
        self.assertEqual(x.reprice[0, 0, 0, 0], 0)
        self.assertGreater(x.reprice[0, 0, 1, 0], 0)
        self.assertTrue(np.isfinite(x.reprice).all())
        self.assertTrue(np.all(x.change[0, :, :, erase, 0] > 0))
        self.assertTrue(np.isnan(x.change[0, :, :, intact]).all())

    def test_field_and_block_corruption(self):
        with TemporaryDirectory() as d:
            folder = Path(d)
            tag = self.sheet.save(folder, self.job, self.seal)
            again = evaluate.Sheet.open(folder, self.job, self.seal, tag)
            np.testing.assert_equal(again.value, self.sheet.value)
            with self.assertRaises((ValueError, FileNotFoundError)):
                evaluate.Sheet.open(folder, records.jobs(2)[1], self.seal, tag)
            with self.assertRaises(ValueError):
                evaluate.Sheet.open(folder, self.job, self.seal, tag[::-1])
            with self.assertRaises(ValueError):
                evaluate.Sheet.open(
                    folder, self.job, replace(self.seal, root=self.seal.root[::-1]), tag
                )
            with self.assertRaises(FileExistsError):
                self.sheet.save(folder, self.job, self.seal)
        x = self.sheet
        half = x.half.copy()
        half[0, 1, 0, 5] += 1
        val = x.value.copy()
        val[0, 0, 0, 0, M.NET] = 0
        for bad in [
            replace(x, value=val),
            replace(x, half=half),
            replace(x, change=x.change[:, :, :, :-1]),
            replace(x, valid=x.valid.astype(float)),
            replace(x, totals=x.totals[::-1, :, ::-1]),
        ]:
            with self.assertRaises(ValueError):
                bad.validate(self.job)

    def test_consistency_before_storing_any_results(self):
        for field in M:
            if field >= M.IMMEDIATE_ERROR:
                continue
            with self.subTest(field=field):
                value = self.sheet.value.copy()
                value[0, 0, 0, 0, field] += 1
                with self.assertRaises(ValueError):
                    replace(self.sheet, value=value).validate(self.job)

    def test_redraw_does_not_inform_another_piece(self):
        value = self.sheet.value.copy()
        value[0, 0, 1, 2, M.INVEST] = 0.001
        value[0, 0, 1, 2, M.SAVE] = 0.001
        with self.assertRaises(ValueError):
            replace(self.sheet, value=value).validate(self.job)

    def test_explicit_digest_required_before_physical_grading(self):
        with TemporaryDirectory() as d:
            for tag in [None, "", "abc", "00" * 32]:
                with (
                    patch(
                        "scripts.campaign.sealed.observed",
                        side_effect=AssertionError("early opening"),
                    ),
                    self.assertRaises(ValueError),
                ):
                    evaluate.run(*self.paths, Path(d) / "fresh", 2, 1, tag)
            self.assertFalse((Path(d) / "fresh").exists())


def reference(sheet, job):
    rows = np.loadtxt("docs/results/campaign/development.tsv", skiprows=1)
    items = rows[:, -1].reshape(2, 12, 3, 3, 8, 6)
    count = 0
    for m in registry.fits(512):
        if m.arm < 30 or m.source != 1:
            continue
        view = View.COMPLETE if m.arm == Arm.SINGLE else View.SHARED
        ids = sealed.where(512, m.method(view))
        for b, (_, f, i, r) in enumerate(job.ids):
            np.testing.assert_allclose(
                sheet.value[b, 0, 0, ids, M.NET],
                items[f, i, r, :, m.arch, m.setting],
                rtol=0.0,
                atol=5.1e-13,
            )
            count += 3
    return count


@unittest.skipUnless(DEV, "set CAM_CAMPAIGN_DEV to the full evaluation root")
class Rehearsal(unittest.TestCase):
    def test_development_sweep_vs_separate_evaluation(self):
        p = Path(DEV)
        ledger = sealed.Ledger.open(p / "offers", 0)
        archive = evaluate.validated(p / "bills", ledger)
        self.assertEqual(len(archive), 6)
        total = sum(reference(sheet, j) for j, sheet in archive.items() if j.n == 512)
        self.assertEqual(total, 1944)
