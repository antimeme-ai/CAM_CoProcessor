"""Issue only from retained numerical forecasts. Verify lineage and repricing."""

import unittest
from dataclasses import replace
from importlib.util import find_spec
from pathlib import Path
from tempfile import TemporaryDirectory

import numpy as np

from scripts.campaign import (
    fit,
    fitting,
    issue,
    layout,
    moments,
    plans,
    records,
    registry,
    release,
)
from scripts.campaign.registry import Arm, Model
from tests.test_campaign_records import small_data


@unittest.skipUnless(
    Path("target/release/cam-campaign").is_file(), "build cam-campaign"
)
class Delivery(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.paid = records.Paid.create(records.jobs(2)[0], small_data())
        cls.batch = fitting.Batch(cls.paid)

    def test_selected_examples_are_literal_refits_on_paid_data(self):
        for m in [
            Model(Arm.UPDATE),
            Model(Arm.UPDATE, 6),
            Model(Arm.MIX8),
            Model(Arm.SVD7),
            Model(Arm.HIGH, 4),
            Model(Arm.SIGNED),
        ]:
            row = self.batch.classical(m)
            items = registry.versions(m, 512)
            out = release.build(self.batch, m, row)
            self.assertEqual(out.actions.shape, (1, 2, len(items), 285))
            with TemporaryDirectory() as root:
                file = Path(root) / "1.npz"
                out.save(file, self.paid, m, row)
                again = release.Packet.open(file, self.paid, m, row)
                np.testing.assert_array_equal(out.actions, again.actions)
            if m.arm == Arm.UPDATE:
                one = self.batch.base(m.source).common
                for k, fee in enumerate((13, 14)):
                    for j, method in enumerate(items):
                        look = {
                            Arm.ONE: plans.Look.ONE,
                            Arm.GREEDY: plans.Look.GREEDY,
                        }.get(method.model.arm, plans.Look.FULL)
                        if method.view == issue.View.ERASE:
                            law = plans.erase(plans.updates(one))
                        elif method.view == issue.View.SIMULTANEOUS:
                            law = plans.simultaneous(one)
                        else:
                            law = None
                        expected = plans.solve(
                            one,
                            fee,
                            None if law is None else plans.quote(law, fee),
                            mode=look,
                        )
                        np.testing.assert_array_equal(
                            out.actions[:, k, j], expected.code
                        )
            if m.arm in (Arm.HIGH, Arm.SIGNED):
                for k, fee in enumerate((13, 14)):
                    expected = moments.decide(row.out, fee, m.arm == Arm.SIGNED)
                    np.testing.assert_array_equal(out.actions[:, k, 0], expected.code)

    def test_invalid_fees_actions_or_linked_weights(self):
        m = Model(Arm.UPDATE)
        row = self.batch.classical(m)
        packet = release.build(self.batch, m, row)
        mutated = packet.actions.copy()
        mutated[..., layout.ROW[0, 2, 0]] = 3
        with self.assertRaises(ValueError):
            replace(packet, actions=mutated).validate(self.paid, m, row)
        with TemporaryDirectory() as root:
            file = Path(root) / "1.npz"
            packet.save(file, self.paid, m, row)
            for x in [
                replace(row, out=row.out[:, :, :, ::-1]),
                self.batch.classical(Model(Arm.UPDATE, 6)),
            ]:
                with self.assertRaises(ValueError):
                    release.Packet.open(file, self.paid, m, x)
            payload = list(records.read(file, 6))
            for i in [1, 2]:
                path = Path(root) / f"changed{i}.npz"
                wrong = payload.copy()
                wrong[i] = wrong[i][::-1]
                records.write(path, *wrong)
                with self.assertRaises(ValueError):
                    release.Packet.open(path, self.paid, m, row)

    def test_missing_forecast_stops_delivery(self):
        job = self.paid.job
        with TemporaryDirectory() as root:
            p = Path(root)
            a, b = p / "fits", p / "deliver"
            job.folder(a).mkdir(parents=True)
            self.batch.save(job.folder(a))
            with self.assertRaises(FileNotFoundError):
                release.block(job, a, b)
            self.assertFalse(job.folder(b).exists())

    @unittest.skipUnless(find_spec("torch") is not None, "requires PyTorch")
    def test_every_registered_view_small_job_and_digest(self):
        job = self.paid.job
        with TemporaryDirectory() as root:
            p = Path(root)
            a, b = p / "fits", p / "delivered"
            fit.classical(job, self.paid.log, a)
            fit.neural(job, a, "cpu")
            outcome = release.block(job, a, b)
            checked = release.block(job, a, b, verify=True)
            np.testing.assert_array_equal(outcome.digest, checked.digest)
            self.assertEqual(outcome.failures, 0)
            self.assertEqual(outcome.changed, 0)
            for m in registry.fits(512):
                row = records.Fit.open(job.folder(a) / f"{m.key}.npz", self.paid, m)
                packet = release.Packet.open(
                    job.folder(b) / f"{m.key}.npz", self.paid, m, row
                )
                self.assertEqual(
                    packet.actions.shape[2], len(registry.versions(m, 512))
                )
                if m.arm == Arm.FIXED_SVD:
                    np.testing.assert_array_equal(
                        packet.actions[:, :, :3], packet.actions[:, :, 3:]
                    )
            # A change smaller than the reconstruction tolerance still
            # changes the attested numerical bank.
            saved = job.folder(a) / "1.npz"
            previous = saved.read_bytes()
            arrays = records.read(saved, 4)
            arrays[3].flat[0] += 5.0e-13
            alt = job.folder(a) / "perturbed.npz"
            records.write(alt, *arrays)
            alt.replace(saved)
            changed = release.block(job, a, b, verify=True)
            self.assertFalse(np.array_equal(outcome.digest, changed.digest))
            saved.write_bytes(previous)

            # Even validly encoded files with swapped fees must not
            # pass an independent recompile on retained paid forecasts.
            path = job.folder(b) / "101.npz"
            values = list(records.read(path, 6))
            self.assertTrue((values[3][:, 0] != values[3][:, 1]).any())
            values[3] = values[3][:, ::-1]
            alt = job.folder(b) / "mutated.npz"
            records.write(alt, *values)
            alt.replace(path)
            with self.assertRaises(ValueError):
                release.block(job, a, b, verify=True)

    def test_device_losses_and_constraints_cannot_contradict_the_saved_outputs(self):
        from scripts.campaign import nets

        m = Model(Arm.RETURNS)
        info, w, _ = self.batch.net_inputs(1).prepare(m.arch)
        out = nets.forecast(info, m.arch, w)
        stats = np.zeros((len(w), 9))
        stats[:, :2] = 1.0
        stats[:, 2:4] = out.loss[:, None]
        data = records.Fit(out.out, w, stats, out.out.copy(), out.valid)
        release.build(self.batch, m, data)
        changed = data.device.copy()
        changed[0] = 0.0
        metrics = data.stats.copy()
        metrics[0, 8] = np.max(abs(changed[0] - data.out[0]))
        with self.assertRaises(ValueError):
            release.build(self.batch, m, replace(data, device=changed, stats=metrics))
        for value in [-1.0, 1.0e-6]:
            altered = stats.copy()
            altered[0, 4] = value
            with self.assertRaises(ValueError):
                release.build(self.batch, m, replace(data, stats=altered))

    def test_subtolerance_forecast_error_cannot_change_an_issued_decision(self):
        data = np.zeros((5, 1, 512, 4, 2), np.uint8)
        data[..., 0] = 1
        b = fitting.Batch(records.Paid.create(self.paid.job, data))
        for arm in [Arm.UPDATE, Arm.HIGH, Arm.SIGNED]:
            m = Model(arm)
            f = b.classical(m)
            out = f.out.copy()
            if arm == Arm.UPDATE:
                out[0, 0, 0, 0] -= 9.0e-13
                out[0, 0, 0, 1] += 9.0e-13
            else:
                out[0, 5] += 9.0e-13
            with self.assertRaises(ValueError):
                release.build(b, m, replace(f, out=out))

    def test_return_head_requires_identical_recompiled_actions(self):
        from scripts.campaign import nets

        m = Model(Arm.RETURNS)
        info, w, _ = self.batch.net_inputs(1).prepare(m.arch)
        w.fill(0.0)
        fit = nets.forecast(info, m.arch, w)
        stats = np.zeros((len(w), 9))
        stats[:, :2] = 1.0
        stats[:, 2:4] = fit.loss[:, None]
        out = fit.out.copy()
        out[0, 0, 2] = -9.0e-13
        stats[0, 8] = 9.0e-13
        bad = records.Fit(out, w, stats, fit.out, fit.valid)
        with self.assertRaises(ValueError):
            release.build(self.batch, m, bad)
