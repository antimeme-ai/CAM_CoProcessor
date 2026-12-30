"""No missing rivals or changes of training evidence between planners."""

import unittest
from pathlib import Path

import numpy as np

from scripts.campaign import registry as reg
from scripts.campaign.issue import View
from scripts.campaign.nets import Arch
from scripts.campaign.registry import Arm, Model


class Enrollment(unittest.TestCase):
    def test_exact_address_sets(self):
        for size in (64, 512, 4096):
            panel = reg.methods(size)
            self.assertEqual(len(panel), 109 if size == 512 else 83)
            self.assertEqual(len({x.key for x in panel}), len(panel))
            self.assertEqual(len(reg.fits(size)), 51 if size == 512 else 47)
            self.assertEqual(
                len({x.model.source for x in panel}), 7 if size == 512 else 6
            )
            self.assertEqual(len(reg.RIVALS), 19)
            self.assertEqual(len(set(reg.RIVALS)), 19)
            self.assertNotIn(reg.PRIMARY, reg.RIVALS)
            self.assertEqual(reg.PRIMARY.key, 3010)
            for x in (*reg.RIVALS, reg.PRIMARY):
                self.assertIn(x, panel)
            for x in panel:
                if x.model.arm >= 10:
                    self.assertIn(x.model.base, reg.fits(size))
                else:
                    self.assertEqual(x.model.source, 0)
                if x.model.source in (2, 3, 4, 5):
                    self.assertEqual(x.view, View.COMPLETE)
                    self.assertIn(
                        x.model.arm, tuple(Arm(j) for j in (20, 21, 22, 23, 24, 26))
                    )
                if x.model.source == 6:
                    self.assertEqual(size, 512)
                    self.assertIn(
                        x.model.arm, (Arm.UPDATE, Arm.MIX8, Arm.JEPA7, Arm.CATEGORICAL)
                    )
        with self.assertRaises(ValueError):
            reg.methods(100)

    def test_exact_settings_and_sharing(self):
        path = Path("docs/results/campaign/tuning.tsv")
        issued = np.loadtxt(path, skiprows=1)
        for j in range(30, 41):
            m = Model(Arm(j))
            self.assertIsInstance(m.arch, Arch)
            self.assertEqual(m.starts, 3)
            row = issued[
                (issued[:, 0] == (int(m.arch) if j <= 37 else 0)) & (issued[:, -1] == 1)
            ][0]
            self.assertEqual(m.setting, int(row[1]))
            self.assertEqual(m.opt, (int(row[2]), row[3]))
        self.assertEqual(Model(Arm.FIXED_MATCH).base.arm, Arm.FIXED_MATCH)
        self.assertEqual(Model(Arm.SVD_MATCH).base.arm, Arm.FIXED_SVD)
        self.assertEqual(Model(Arm.CAT_MATCH).base.arm, Arm.CATEGORICAL)
        self.assertEqual(Model(Arm.GREEDY).base.arm, Arm.UPDATE)
        self.assertEqual(Model(Arm.ONE).base.arm, Arm.UPDATE)
        self.assertEqual(Model(Arm.MIX8).starts, 1)
        self.assertEqual(Model(Arm.MIX8, 4).source, 4)
        self.assertEqual(Model(Arm.UPDATE, 6).base.source, 6)
        self.assertEqual(Model(Arm.PRIOR).source, 0)

    def test_every_registered_view_has_a_defined_interpretation(self):
        panel = reg.methods(512)
        for j in range(30, 41):
            m = Model(Arm(j))
            if m.arch == Arch.DIRECT:
                views = {View.SHARED}
            elif m.arch == Arch.SINGLE:
                views = {View.COMPLETE, View.SHARED}
            else:
                views = {View.COMPLETE, View.SHARED, View.LOCAL}
                if j in (30, 35):
                    views.add(View.ERASE)
            self.assertEqual({x.view for x in panel if x.model == m}, views)
        self.assertEqual(
            {x.model.arm for x in panel if x.view == View.ERASE},
            {Arm.CATEGORICAL, Arm.MIX8, Arm.UPDATE, Arm.JEPA7},
        )
        self.assertEqual(
            {x.model.arm for x in panel if x.view == View.SIMULTANEOUS}, {Arm.UPDATE}
        )

    def test_published_key_and_model_ids(self):
        from io import StringIO

        out = StringIO()
        reg.report(out)
        self.assertEqual(
            out.getvalue(), Path("docs/results/campaign/methods.tsv").read_text()
        )
