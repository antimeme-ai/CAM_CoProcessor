"""A single paid log and its estimator must reproduce complete offered orders."""

import os
import subprocess
import sys
import unittest
from dataclasses import replace
from pathlib import Path
from tempfile import TemporaryDirectory
from unittest.mock import patch

import numpy as np

from scripts.campaign import portable, records, sealed
from scripts.campaign.layout import validate_policy
from scripts.campaign.registry import FEES

EXAMPLE = os.environ.get("CAM_CAMPAIGN_SMALL")
DEV = os.environ.get("CAM_CAMPAIGN_DEV")


@unittest.skipUnless(EXAMPLE, "specify the small release")
class Issued(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        p = Path(EXAMPLE)
        ledger = sealed.Ledger.open(p / "issued", 2)
        cls.job = records.jobs(2)[0]
        cls.saved = sealed.Saved.open(p / "fits", p / "issued", cls.job, ledger)
        cls.ledger = ledger
        cls.samples = {
            k: portable.File.select(cls.saved, ledger, k) for k in portable.KEYS
        }

    def test_exact_menu_and_isolated_assembly(self):
        methods = []
        self.assertEqual(len(self.samples), 14)
        for k, file in self.samples.items():
            with TemporaryDirectory() as d:
                path = Path(d) / f"{k}.npz"
                tag = file.save(path)
                with patch(
                    "scripts.campaign.records.Paid.open",
                    side_effect=AssertionError("other source"),
                ):
                    controller = portable.File.open(path, tag).controller()
                self.assertEqual(controller.model.key, k)
                self.assertEqual(len(list(Path(d).iterdir())), 1)
                np.testing.assert_equal(file.log, self.saved.paid.source(k % 10)[0])
                self.assertTrue(controller.valid)
                for x in controller.methods:
                    methods.append(x.key)
                    for i, f in enumerate(FEES):
                        row = controller.get(x.key, f)
                        j = sealed.where(512, x)[0]
                        validate_policy(row.code)
                        np.testing.assert_equal(row.code, self.saved.codes[0, i, j])
                        self.assertEqual(row.price.fee, f)
                        self.assertEqual(row.price.signed, k == 361)
                        np.testing.assert_equal(row.price.code, row.code)
                with self.assertRaises((ValueError, TypeError)):
                    controller.get(4010, 13)
                with self.assertRaises(ValueError):
                    controller.get(controller.methods[0].key, 12)
        self.assertEqual(
            methods,
            [
                1011,
                1012,
                1014,
                1510,
                1511,
                1513,
                1810,
                1811,
                1813,
                2210,
                2211,
                2212,
                2221,
                2231,
                2241,
                2251,
                2410,
                2411,
                2421,
                3010,
                3011,
                3012,
                3013,
                3510,
                3511,
                3512,
                3513,
                3610,
                3710,
                3711,
            ],
        )

    def test_identity_does_not_follow_from_training_statistics(self):
        item = self.samples[301]
        variant = replace(item, log=item.log[::-1])
        old = item.controller().get(3010, 13)
        new = variant.controller().get(3010, 13)
        np.testing.assert_equal(old.code, new.code)
        with TemporaryDirectory() as d:
            tag = item.save(Path(d) / "a.npz")
            path = Path(d) / "b.npz"
            self.assertNotEqual(variant.save(path), tag)
            with self.assertRaises(ValueError):
                portable.File.open(path, tag)
        self.assertEqual(item.log.dtype, np.uint8)
        self.assertEqual(item.log.shape, (512, 4, 2))
        self.assertEqual(item.theta.shape, (1090,))
        self.assertEqual(item.raw.shape, (28, 21))

    def test_reject_inconsistent_parameters_shape_or_price(self):
        file = self.samples[301]
        theta = file.theta.copy()
        theta[10] += 0.09
        log = file.log.copy()
        i, j = np.argwhere(log[:, :, 0] > 1)[0]
        log[i, j, 1] = 0
        header = file.header.copy()
        header[5] = 1
        for bad in [
            replace(file, theta=theta),
            replace(file, log=log),
            replace(file, header=header),
            replace(file, raw=file.raw[:, ::-1]),
            replace(file, fees=file.fees[::-1]),
            replace(file, methods=file.methods[::-1]),
            replace(file, code=file.code[::-1]),
            replace(file, code=file.code[:, :, :-1]),
            replace(file, theta=file.theta.astype(np.float32)),
            replace(file, root=file.root[1:]),
        ]:
            with self.assertRaises(ValueError):
                bad.controller()
        for k in (221, 222, 241, 242):
            item = self.samples[k]
            with self.assertRaises(ValueError):
                replace(item, theta=item.theta[::-1]).controller()
        a = self.samples[222]
        with self.assertRaises(ValueError):
            replace(a, log=self.samples[221].log).controller()
        self.assertTrue(np.any((a.log[:, :, 0] > 1) & (a.log[:, :, 1] == 0)))

    def test_failed_neural_fit_has_no_price_surface(self):
        item = self.samples[301]
        status = item.header.copy()
        status[-1] = 0
        code = np.zeros_like(item.code)
        empty = replace(
            item, header=status, raw=np.empty(0), theta=np.empty(0), code=code
        )
        z = empty.controller()
        self.assertFalse(z.valid)
        order = z.get(3010, 13)
        self.assertIsNone(order.price)
        self.assertFalse(order.code.any())
        for wrong in [replace(empty, raw=item.raw), replace(empty, code=item.code)]:
            with self.assertRaises(ValueError):
                wrong.controller()
        with self.assertRaises(ValueError):
            replace(
                self.samples[222],
                header=status,
                raw=np.empty(0),
                theta=np.empty(0),
                code=code,
            ).controller()

    def test_deploy_in_fresh_process_and_use_emitted_bytes(self):
        with TemporaryDirectory() as d:
            p = Path(d) / "222.npz"
            pin = self.samples[222].save(p)
            output = p.with_suffix(".bin")
            result = subprocess.run(
                [
                    sys.executable,
                    "-m",
                    "scripts.campaign.portable",
                    p,
                    "2221",
                    "14",
                    "--expected",
                    pin,
                    "--row",
                    "3",
                    "--write",
                    output,
                ],
                capture_output=True,
                check=True,
            )
            self.assertIn(b"row 3", result.stdout)
            self.assertIn(b"type 2", result.stdout)
            self.assertIn(b"type 3", result.stdout)
            self.assertEqual(len(output.read_bytes()), 285)
            run = subprocess.check_output(
                [
                    "target/release/cam-campaign",
                    "trace",
                    "14",
                    output,
                    "0",
                    "0",
                    "12",
                    "22",
                ]
            )
            self.assertIn(b"declarations=2 passes=2", run)


@unittest.skipUnless(DEV, "specify development evaluation root")
class Rehearsal(unittest.TestCase):
    def test_batched_release_reproduced_with_only_one_log(self):
        p = Path(DEV)
        ledger = sealed.Ledger.open(p / "offers", 0)
        job = records.Job(0, 512, 0)
        data = sealed.Saved.open(p / "rehearsal", p / "offers", job, ledger)
        for k in portable.KEYS:
            x = portable.File.select(data, ledger, k)
            for m in x.controller().methods:
                i = sealed.where(512, m)[0]
                np.testing.assert_equal(
                    x.code[:, list(x.methods).index(m.key)], data.codes[0, :, i]
                )
