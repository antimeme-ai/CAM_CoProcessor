"""Each numerical fit can be restored using only its own paid acquisitions."""

import unittest
from dataclasses import replace
from importlib.util import find_spec
from pathlib import Path
from tempfile import TemporaryDirectory

import numpy as np

from scripts.campaign import banks, fitting, records, registry
from scripts.campaign.registry import Arm, Model
from tests.test_campaign_records import small_data


@unittest.skipUnless(
    Path("target/release/cam-campaign").is_file(), "build cam-campaign"
)
class Fitting(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.paid = records.Paid.create(records.jobs(2)[0], small_data())

    def test_classical_reload_and_parameter_corruption(self):
        block = fitting.Batch(self.paid)
        for m in registry.fits(512):
            if m.arm >= 30:
                continue
            row = block.classical(m)
            row.validate(self.paid, m)
            block.verify(m, row)
            if m.arm in (Arm.UPDATE, Arm.PAIR, Arm.SIGNED, Arm.GRID, Arm.MIX8):
                out = row.out.copy()
                out.flat[1] += 1.0e-4
                with self.assertRaises(ValueError):
                    block.verify(m, replace(row, out=out))
            if row.theta.size:
                w = row.theta.copy()
                w.flat[-1] += 1.0e-5
                with self.assertRaises(ValueError):
                    block.verify(m, replace(row, theta=w))
        full = banks.full(self.paid.full)
        np.testing.assert_array_equal(block.base(1).raw.one, full.one)
        np.testing.assert_array_equal(block.base(1).raw.pair, full.pair)
        self.assertFalse(np.array_equal(block.base(1).raw.pair, block.base(6).raw.pair))
        np.testing.assert_allclose(
            block.classical(Model(Arm.PAIR)).out,
            banks.smooth(full, 128).pair
            / banks.smooth(full, 128).pair.sum(-1, keepdims=True),
        )

    def test_other_sources_cannot_enter_a_selective_model(self):
        data = self.paid.log.copy()
        # Replace just an unseen value in the full log. Use a missing
        # type-2 or type-3 singleton in every other collection.
        missing = np.all(data[1:, ..., 1] == 0, axis=0) & (data[0, ..., 1] != 0)
        self.assertTrue(missing.any())
        v = data[0, ..., 1]
        v[missing] = 1 + v[missing] % 3
        modified = records.Paid.create(self.paid.job, data)
        a, b = fitting.Batch(self.paid), fitting.Batch(modified)
        self.assertTrue((a.base(1).common != b.base(1).common).any())
        for m in [Model(Arm.MIX8, 2), Model(Arm.HIGH, 4), Model(Arm.GRID, 5)]:
            x, y = a.classical(m), b.classical(m)
            np.testing.assert_array_equal(x.digest(self.paid, m), y.digest(modified, m))

    def test_read_stored_banks_and_refuse_changed_records(self):
        x = fitting.Batch(self.paid)
        with TemporaryDirectory() as root:
            directory = Path(root)
            x.save(directory)
            y = fitting.Batch.open(directory, self.paid.job)
            for k in (1, 6):
                np.testing.assert_array_equal(y.base(k).common, x.base(k).common)
            self.assertRaises(ValueError, x.base, 2)
            fields = records.read(directory / "1.npz", 4)
            fields[1].flat[0] += 1
            changed = directory / "0x.npz"
            records.write(changed, *fields)
            changed.replace(directory / "1.npz")
            with self.assertRaises(ValueError):
                fitting.Batch.open(directory, self.paid.job)

    @unittest.skipUnless(find_spec("torch") is not None, "requires PyTorch")
    def test_neural_reload_and_failure_status(self):
        from scripts.campaign import learn

        learn.setup("cpu")
        x = fitting.Batch(self.paid)
        for m in [
            Model(Arm.JEPA7),
            Model(Arm.FIXED_SVD),
            Model(Arm.SINGLE),
            Model(Arm.RETURNS),
            Model(Arm.CATEGORICAL, 6),
        ]:
            row, times = x.neural(m, "cpu")
            self.assertTrue(row.valid.all())
            self.assertGreater(min(times), 0)
            x.verify(m, row)
            w = row.theta.copy()
            w[0, 0] += 1.0
            with self.assertRaises(ValueError):
                x.verify(m, replace(row, theta=w))
            flags = row.stats.copy()
            flags[1, 0] = 0
            with self.assertRaises(ValueError):
                x.verify(m, replace(row, stats=flags))
            fail = replace(row, stats=flags, valid=np.array([True, False, True]))
            x.verify(m, fail)

    def test_trajectories_and_validity_of_each_optimization_start(self):
        x = fitting.Batch(self.paid)
        for arm in (Arm.GRID, Arm.MIX8):
            m = Model(arm)
            good = x.classical(m)
            fake = good.stats.copy()
            fake[0, 0] = -1.0e8
            with self.assertRaises(ValueError):
                x.verify(m, replace(good, stats=fake))
        fake = good.stats.copy()
        fake[0, -4:] = fake[0, -4:].max()
        self.assertTrue((fake != good.stats).any())
        with self.assertRaises(ValueError):
            x.verify(m, replace(good, stats=fake))

    def test_categorical_outputs_cannot_use_negative_cell_repair(self):
        from scripts.campaign import nets

        m = Model(Arm.CATEGORICAL)
        x = fitting.Batch(self.paid)
        info, w, _ = x.net_inputs(1).prepare(m.arch)
        fit = nets.forecast(info, m.arch, w)
        stats = np.zeros((len(w), 9))
        stats[:, :2] = 1.0
        stats[:, 2:4] = fit.loss[:, None]
        device = fit.out.copy()
        device[0, 0, 1] += device[0, 0, 0] + 1.0
        device[0, 0, 0] = -1.0
        stats[0, 8] = np.abs(fit.out[0] - device[0]).max()
        row = records.Fit(fit.out, w, stats, device, fit.valid)
        with self.assertRaises(ValueError):
            x.verify(m, row)
        spikes = device.copy()
        spikes[0] = 0
        spikes[0, :, 0] = 1.0
        stats[0, 8] = np.abs(fit.out[0] - spikes[0]).max()
        with self.assertRaises(ValueError):
            x.verify(m, replace(row, device=spikes))
        # A failed device optimization cannot conceal a stale CPU
        # reconstruction which is separately marked as valid.
        stats[0, 0] = 0
        bad = replace(row, valid=np.array([False, True, True]), out=device)
        with self.assertRaises(ValueError):
            x.verify(m, bad)

    def test_equal_mixture_score_cannot_replace_the_chosen_pairing(self):
        from scripts.campaign import bridge, probability

        profiles = np.repeat(np.array([10, 12, 20, 22], np.uint8), 128)[:, None].repeat(
            4, 1
        )
        log = np.stack([bridge.collect(profiles, i)[0] for i in range(1, 6)])[:, None]
        batch = fitting.Batch(records.Paid.create(records.jobs(2)[0], log))
        m = Model(Arm.MIX8)
        row = batch.classical(m)
        w = row.theta.copy().reshape(1, 8, 2, 3)
        w[:, :, 1] = w[:, ::-1, 1].copy()
        changed = probability.masses(w, np.full((1, 8), 1 / 8))
        self.assertGreater(np.abs(changed - row.out).max(), 0.01)
        with self.assertRaises(ValueError):
            batch.verify(m, replace(row, theta=w.reshape(1, -1), out=changed))
