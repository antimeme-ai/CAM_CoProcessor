"""Small known witnesses for bank spectra, raw fit prices and uncertainty."""

import os
import unittest
from dataclasses import replace
from pathlib import Path

import numpy as np

from scripts.campaign import (
    common,
    decoder,
    diagnostics,
    moments,
    plans,
    records,
    registry,
    sealed,
)
from scripts.campaign.diagnostics import Detail as D
from scripts.campaign.issue import View
from scripts.campaign.registry import Arm, Model
from scripts.campaign.scores import Metric as M


class Components(unittest.TestCase):
    def test_alignment_failure_by_ignoring_all_histories(self):
        x = np.ones((2, 28, 21))
        x[0, 0, 0] = 2
        x[1, 5, 16] = 25
        c = x.sum(1) / x.sum((1, 2))[:, None]
        raw = c[:, None] + np.zeros_like(x)
        sigma = np.zeros((2, 20))
        for i in range(2):
            a = x[i] / x[i].sum()
            sigma[i] = np.linalg.svd(
                a / np.sqrt(a.sum(1)[:, None] * a.sum(0)), compute_uv=False
            )[1:]
        training, tail, gap = diagnostics.alignment(raw, x, sigma, 7)
        np.testing.assert_allclose(training, sigma[:, 0] ** 2)
        np.testing.assert_allclose(gap, training)
        np.testing.assert_allclose(tail, 0, atol=1.0e-14)
        # Exact identity at all twenty nonconstant coordinates.
        raw = x / x.sum(-1, keepdims=True)
        for t in diagnostics.alignment(raw, x, sigma, 20):
            np.testing.assert_allclose(t, 0, atol=1.0e-14)
        with self.assertRaises(ArithmeticError):
            diagnostics.alignment(raw, x, sigma, 0)

    def test_signed_negative_bounds_and_unseen_counts(self):
        q = moments._prior_values(True)[None].repeat(2, 0)
        q[1, 1] = -2
        counts = np.ones_like(q)
        counts[0, [2, 14]] = 0
        row = records.Fit.plain(q, np.zeros_like(q), counts)
        a = diagnostics.violations(row, True)
        np.testing.assert_array_equal(a[0], [2, 0, 0, 0, 0])
        self.assertEqual(a[1, 0], 0)
        self.assertGreater(a[1, 1], a[1, 2])
        self.assertTrue(np.all(a[1, 2:] > 0))
        for k, fee in enumerate([13, 14]):
            g = moments.gains(q, fee, True)
            m = moments.likelihoods(q, True)
            outside = sum(
                not (-fee / 2 * l - 1.0e-10 <= t <= (12 - fee / 2) * l + 1.0e-10)
                for pair, l in zip(g[1], m[1, :84], strict=True)
                for t in pair
            )
            self.assertEqual(a[1, 3 + k], outside)


EXAMPLE = os.environ.get("CAM_CAMPAIGN_SMALL")


@unittest.skipUnless(EXAMPLE, "specify a small release")
class Retained(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        p = Path(EXAMPLE)
        job = records.jobs(2)[0]
        ledger = sealed.Ledger.open(p / "issued", 2)
        saved = sealed.Saved.open(p / "fits", p / "issued", job, ledger)
        cls.law = sealed.observed(p / "work", saved.paid).laws[0]
        cls.saved = saved
        cls.a = diagnostics.measure(saved, cls.law[None])

    def test_derived_spectra_and_rank(self):
        a = self.a.spectra
        self.assertEqual(a.shape, (1, 2, 4, 22))
        np.testing.assert_equal(a[0, 0, :2, :2], [[28, 21], [28, 21]])
        self.assertEqual((a[0, 0, 0, 2:] > 1.0e-10).sum(), 7)
        self.assertEqual((a[0, 0, 1, 2:] > 1.0e-10).sum(), 14)
        self.assertEqual((a[0, 1, 0, 2:] > 1.0e-10).sum(), 0)
        for k, src in enumerate((1, 6)):
            np.testing.assert_equal(a[0, k, 3, 2:], self.saved.spectra[src][2][0])
        self.assertEqual(self.a.events.shape, (1, 5, 70, 5))
        for i, m in enumerate(diagnostics.PRODUCTS):
            z = self.saved.fits[m]
            np.testing.assert_equal(self.a.events[:, i, :, 0], z.stats)
            np.testing.assert_equal(self.a.events[:, i, :, 1], z.theta)
            np.testing.assert_equal(self.a.events[:, i, :, 2], z.out)
        self.assertTrue(np.all(self.a.events[:, :, 0] == [512, 512, 1, 1, 1]))
        np.testing.assert_allclose(
            self.a.events[0, 1:, 1, 3],
            self.law[:, 0, 1].mean() / 100,
            atol=1.0e-15,
            rtol=0.0,
        )

    def test_issues_prediction_conditionals_and_signed_errors(self):
        a = self.a
        expected = np.full((1, 181, len(M)), np.nan)
        for fee in (13, 14):
            for draw in range(2):
                f = common.forced(self.law, fee, bool(draw))
                a.errors(expected, slice(0, 1), f)
                j = sealed.where(512, registry.PRIMARY)[1]
                e = self.saved.fits[registry.PRIMARY.model].out[[1]]
                base = self.saved.base(1).common
                law = decoder.reconcile(e, base)
                stats = np.asarray(
                    f.error(plans.quote(law.joint, fee), pair=law.joint, one=law.one)
                )[:, 0]
                np.testing.assert_allclose(
                    expected[0, j, M.IMMEDIATE_ERROR : M.PRODUCT_IMMEDIATE],
                    stats,
                    atol=1.0e-14,
                )
                self.assertAlmostEqual(expected[0, j, M.CELL_ERROR], f.cell_error(e)[0])
                self.assertEqual(a.detail[0, j, D.NEGATIVE], np.sum(e < 0))
                self.assertEqual(a.detail[0, j, D.MISSING], np.sum(law.missing))
                self.assertAlmostEqual(
                    a.detail[0, j, D.MARGINAL_TV], law.drift.sum(-1).mean() / 2
                )
                erase = sealed.where(512, Model(Arm.UPDATE).method(View.ERASE))[0]
                intact = sealed.where(512, Model(Arm.UPDATE).method())[0]
                for field in [M.MARGINAL_ERROR, M.IMMEDIATE_ERROR, M.DRIFT]:
                    self.assertAlmostEqual(
                        expected[0, erase, field], expected[0, intact, field]
                    )
                self.assertGreater(expected[0, erase, M.DRIFT], 0)
                simultaneous = sealed.where(
                    512, Model(Arm.UPDATE).method(View.SIMULTANEOUS)
                )[0]
                self.assertAlmostEqual(expected[0, simultaneous, M.DRIFT], 0)
                for m in registry.methods(512):
                    pos = list(sealed.where(512, m))
                    e = expected[0, pos, M.IMMEDIATE_ERROR :]
                    if m.model.arm in (Arm.SIGNED, Arm.HIGH):
                        self.assertTrue(np.isfinite(e[:, 6:9]).all())
                        self.assertTrue(np.isnan(e[:, :6]).all())
                    elif m.model.arm >= 10 or m.model.arm == Arm.PRIOR:
                        self.assertTrue(np.isfinite(e[:, :4]).all())
                        if m.model.arm == Arm.RETURNS:
                            self.assertTrue(np.isnan(e[:, 4:]).all())
                        else:
                            self.assertTrue(np.isfinite(e[:, 4:6]).all())
                    else:
                        self.assertTrue(np.isnan(e).all())
        self.assertTrue(np.isnan(expected[:, :, : M.IMMEDIATE_ERROR]).all())

    def test_a_failed_fit_has_no_numerical_forecast(self):
        m = registry.PRIMARY.model
        row = self.saved.fits[m]
        x = row.out.copy()
        x[1] = np.nan
        valid = np.array([True, False, True])
        fits = self.saved.fits.copy()
        fits[m] = replace(row, valid=valid, out=x)
        flags = self.saved.valid.copy()
        for v in registry.versions(m, 512):
            flags[0, sealed.where(512, v)[1]] = False
        bad = replace(self.saved, fits=fits, valid=flags)
        a = diagnostics.measure(bad, self.law[None])
        e = np.full((1, 181, len(M)), np.nan)
        a.errors(e, slice(0, 1), common.forced(self.law, 13))
        for v in registry.versions(m, 512):
            cols = sealed.where(512, v)
            self.assertTrue(np.isnan(e[0, cols[1]]).all())
            self.assertTrue(np.isnan(a.detail[0, cols[1]]).all())
            self.assertTrue(np.isfinite(e[0, cols[2], M.CELL_ERROR]))
        np.testing.assert_equal(a.detail[flags], self.a.detail[flags])

    def test_scoring_is_bound_to_the_actual_law(self):
        swapped = self.law[::-1].copy()
        with self.assertRaises(ValueError):
            diagnostics.measure(self.saved, swapped[None])
        swapped[0, 0] = self.law[0, 1]
        with self.assertRaises(ValueError):
            self.a.errors(
                np.full((1, 181, len(M)), np.nan),
                slice(0, 1),
                common.forced(swapped, 13),
            )

    def test_exposed_events_have_their_own_population_expectation(self):
        term = moments.TERMS.index((0, 0, 0, 2))
        laws = self.law / 100
        x = laws[:, 0, 1]
        y = laws[:, 1, 1]
        data = self.a.events[0, :, term]
        self.assertAlmostEqual(data[-1, 3], (x**3 * y).mean())
        self.assertAlmostEqual(data[2, 4], data[2, 3])
        self.assertAlmostEqual(data[3, 4], (x * x * laws[:, 0, 0] * y).mean())
        self.assertAlmostEqual(data[4, 4], data[3, 4])
        self.assertNotAlmostEqual(data[3, 3], data[3, 4])

    def test_variance_deficit_reported_only_after_common_marginal_repair(self):
        a, b = [
            sealed.where(512, Model(Arm.JEPA7).method(v))
            for v in (View.SHARED, View.ERASE)
        ]
        np.testing.assert_equal(
            self.a.detail[0, a, D.NON_PSD], self.a.detail[0, b, D.NON_PSD]
        )
        self.assertTrue(np.all(self.a.detail[0, a, D.NON_PSD] > 0))
        np.testing.assert_array_equal(
            (decoder.variance_gap(self.a.pair[0, b]) > 1.0e-10).sum(1), 0
        )
