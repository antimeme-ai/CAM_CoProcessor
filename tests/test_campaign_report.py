"""Publish every numerical condition, with the run identity fixed in advance."""

import os
import unittest
from pathlib import Path
from tempfile import TemporaryDirectory
from unittest.mock import patch

import numpy as np

from scripts.campaign import records, registry, report, sealed
from tests.test_campaign_tables import csv_records

EXAMPLE = os.environ.get("CAM_CAMPAIGN_SMALL")


@unittest.skipUnless(EXAMPLE, "specify the small release")
class Export(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        p = Path(EXAMPLE)
        ledger = sealed.Ledger.open(p / "issued", 2)
        digest = ledger.root.tobytes().hex()
        scored = records.stamp(*records.read(p / "bills" / "0.npz", 3)).tobytes().hex()
        cls.inputs = (p / "fits", p / "issued", p / "bills")
        cls.tags = (2, digest, scored)

    def test_require_the_named_scores_before_export(self):
        for tags in [
            (2, None, None),
            (2, self.tags[1], "00" * 32),
            (0, *self.tags[1:]),
        ]:
            with TemporaryDirectory() as d:
                p = Path(d) / "out"
                with self.assertRaises(ValueError):
                    report.run(*self.inputs, p, *tags)
                self.assertFalse(p.exists())

    def test_timing_provenance(self):
        job = records.jobs(2)[0]
        fit, issued, _ = self.inputs
        good = report.timing(job, fit, issued)
        self.assertEqual(len(good), 2 + len(registry.fits(512)))
        self.assertEqual(sum(r[2] for r in good), 73)
        data = np.loadtxt
        for k in range(3):

            def mix(path, *args, k=k, **kw):
                a = data(path, *args, **kw)
                if Path(path).stem == str(k):
                    a[-1, 0] = a[1, 0]
                return a

            with patch("numpy.loadtxt", side_effect=mix), self.assertRaises(ValueError):
                report.timing(job, fit, issued)
        with (
            patch("numpy.loadtxt", return_value=np.zeros((4, 5))),
            self.assertRaises(ValueError),
        ):
            report.timing(job, fit, issued)

    def test_every_example_decision_on_both_laws(self):
        with TemporaryDirectory() as d:
            root = Path(d) / "out"
            self.assertFalse(report.run(*self.inputs, root, *self.tags))
            for name in ("net", "work", "tasks.tsv.gz"):
                data = list(csv_records(root, name))
                self.assertEqual(len(data), 109 * 2 * 2 * 2)
                addresses = {
                    (x["family"], x["fee"], x["redraw"], x["method"]) for x in data
                }
                self.assertEqual(len(addresses), len(data))
            rows = list(csv_records(root, "challenge"))
            self.assertEqual(len(rows), 38)
            self.assertTrue(all(int(x["promotion"]) == 0 for x in rows))
            self.assertEqual(
                {int(x["rival"]) for x in rows}, {x.key for x in registry.RIVALS}
            )
            unique = list(csv_records(root, "blocks"))
            self.assertEqual(sum(int(x["native"]) for x in unique), 571 * 2401)
            totals = list(csv_records(root, "timing"))
            self.assertEqual(sum(int(x["count"]) for x in totals), 146)
            self.assertEqual(sum(int(x["policies"]) for x in totals), 688)
            self.assertEqual(len(list(csv_records(root, "triggers"))), 672)
            for tag in self.tags[1:]:
                self.assertIn(tag, (root / "identity.tsv").read_text())
            with self.assertRaises(FileExistsError):
                report.run(*self.inputs, root, *self.tags)
