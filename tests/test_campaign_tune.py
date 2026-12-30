"""A selection value represents a complete run, including failed fits."""

import unittest
from importlib.util import find_spec
from pathlib import Path
from unittest.mock import patch

import numpy as np

from scripts.campaign import banks, issue, layout, nets, training, tune
from tests.test_campaign_nets import example


class Tuning(unittest.TestCase):
    def test_equal_rates_steps_and_tie_order(self):
        self.assertEqual(
            tune.OPTIONS,
            (
                (96, 0.003),
                (96, 0.01),
                (96, 0.03),
                (384, 0.003),
                (384, 0.01),
                (384, 0.03),
            ),
        )
        scores = np.zeros((2, 12, 3, 3, 8, 6))
        scores[:, :, :, :, 1, 5] = 2.0
        scores[:, :, :, :, 1, 2] = 2.0 - 5.0e-12
        scores[:, :, :, :, 2, 5] = 1.0
        scores[0, 0, 0, 1, 3, 3] = 1
        scores[0, 0, 0, 0, 3, 4] = 2
        scores[1, 11, 2, 2, 4, 1] = 1
        np.testing.assert_array_equal(tune.choose(scores), [0, 2, 5, 4, 1, 0, 0, 0])
        with self.assertRaises(ValueError):
            tune.choose(scores[:, :, :, :2])
        scores[0, 0, 0, 2, 3, 3] = np.nan
        with self.assertRaises(ValueError):
            tune.choose(scores)

    def test_start_address_and_development_guards(self):
        bank, _ = example()
        data = training.starts(bank, np.array([[0, 1, 0, i] for i in range(3)]))
        for i in range(9):
            np.testing.assert_array_equal(data.ids[i], [0, 1, 0, i // 3, i % 3])
            np.testing.assert_array_equal(data.bank.one[i], bank.one[i // 3])
            np.testing.assert_array_equal(data.bank.pair[i], bank.pair[i // 3])
        self.assertEqual(len(data.common), 9)
        with (
            patch(
                "numpy.load",
                return_value=np.broadcast_to(np.uint8(0), (2, 96, 3, 4096, 4, 2)),
            ),
            patch(
                "scripts.campaign.logs.validate",
                side_effect=AssertionError("read comparison"),
            ),
            self.assertRaises(ValueError),
        ):
            tune.development_data(Path("unused"))

    def test_smoke_refuses_wrong_header_before_validation(self):
        for shape in ((2, 12, 3, 4096, 4, 2), (2, 96, 3, 4096, 4, 2)):
            with (
                patch("numpy.load", return_value=np.broadcast_to(np.uint8(0), shape)),
                patch(
                    "scripts.campaign.logs.validate",
                    side_effect=AssertionError("read outside example"),
                ),
                self.assertRaises(ValueError),
            ):
                tune.smoke(Path("unused"), "cpu")

    def test_failed_or_disagreeing_predictions_remain_visible(self):
        bank, ids = example()
        arch = nets.Arch.SINGLE
        one = banks.single(bank.one)
        a = nets.prepare(bank, arch)
        init = nets.initialize(a, arch, ids)
        simulated = nets.forecast(a, arch, init)
        simulated.valid[1] = False
        simulated.out[2] = [0.01, 0.5, 0.49]
        report = training.replay(a, arch, init, simulated)
        np.testing.assert_array_equal(report.valid, [True, False, True])
        self.assertGreater(report.error[2], 0.01)
        delivery = report.plan(one, (13, 14), (issue.View.COMPLETE, issue.View.SHARED))
        self.assertEqual(delivery.actions.shape, (3, 2, 2, 285))
        np.testing.assert_array_equal(delivery.actions[1], 0)
        np.testing.assert_array_equal(delivery.changed[0], 0)
        self.assertGreater(delivery.changed[2].sum(), 0)
        self.assertGreater(delivery.active[2].sum(), 0)
        self.assertTrue(np.all(delivery.active <= layout.ACTIVE.sum()))
        self.assertTrue(np.all(delivery.active <= delivery.changed))

    @unittest.skipUnless(find_spec("torch") is not None, "requires PyTorch")
    def test_small_repeat_restores_every_deployment_from_numpy_only(self):
        bank, ids = example()
        data = training.starts(bank, ids[:, :4])
        from scripts.campaign import learn

        learn.setup("cpu")
        for arch in nets.Arch:
            info, init, prepare = data.prepare(arch)
            self.assertGreaterEqual(prepare, 0.0)
            pair = learn.train(info, arch, init, "cpu", 0.01, (2, 4))
            independent = learn.train(info, arch, init, "cpu", 0.01, (4,))[0]
            np.testing.assert_array_equal(pair[-1].theta, independent.theta)
            report = training.replay(info, arch, independent.theta, independent.pred)
            decisions = report.plan(data.common, (13, 14), (issue.primary(arch),))
            np.testing.assert_array_equal(decisions.changed, 0)
            for i in range(len(init)):
                single = nets.apply(
                    arch, independent.theta[i : i + 1], info.c[i : i + 1]
                )
                one = data.common[i : i + 1]
                estimate = issue.network(arch, single.out, one, single.valid)
                for j, fee in enumerate((13, 14)):
                    np.testing.assert_array_equal(
                        decisions.actions[i, j, 0],
                        estimate.code(one, fee, issue.primary(arch))[0],
                    )
