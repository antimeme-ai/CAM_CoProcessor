"""How the same predictions enter the different comparisons."""

import unittest

import numpy as np

from scripts.campaign import banks, decoder, issue, layout, nets, plans
from scripts.campaign.issue import View
from tests.test_campaign_nets import example


def known(p):
    rows = np.stack((1 - p, p / 3, p * 2 / 3), axis=-1)
    return np.broadcast_to(rows[:, None], (len(rows), 84, 2, 3)).copy()


class Deliver(unittest.TestCase):
    def test_controlled_first_and_last_questions(self):
        own = known(np.array([[0.9, 0.2], [0.6, 0.01]]))
        common = known(np.array([[0.05, 0.8], [0.001, 0.4]]))
        pred = issue.single(own)
        for fee in (13, 14):
            complete = pred.code(common, fee, View.COMPLETE)
            shared = pred.code(common, fee, View.SHARED)
            np.testing.assert_array_equal(complete, plans.solve(own, fee).code)
            # All final two high decisions see the same own pair. The
            # first decision on a single high uses the specified predictor.
            np.testing.assert_array_equal(
                complete[:, layout.LEFT == 2], shared[:, layout.LEFT == 2]
            )
            row = layout.ROW[0, 1, 0]
            self.assertEqual(complete[0, row], 2)
            self.assertEqual(shared[0, row], 0)
            self.assertTrue(
                np.any(complete[:, layout.LEFT == 4] != shared[:, layout.LEFT == 4])
            )
            np.testing.assert_array_equal(
                shared,
                plans.solve(common, fee, plans.quote(plans.updates(own), fee)).code,
            )

    def test_erasure_holds_order_specific_marginals(self):
        one = known(np.full((1, 2), 6.4 / 12))
        one[:, 1:7] = known(np.full((1, 2), 7 / 12))[:, 1:7]
        p = issue.single(one)
        fee = 13
        row = layout.ROW[0, 2, 0]
        self.assertEqual(p.code(one, fee, View.ERASE)[0, row], 30)
        self.assertEqual(p.code(one, fee, View.SIMULTANEOUS)[0, row], 0)
        self.assertAlmostEqual(p.terms(one, fee, View.ERASE).first[0, 0, 0, 0], -0.1)
        self.assertAlmostEqual(
            p.terms(one, fee, View.ERASE).branch[0, 0, 0, 0].sum(), 0.5
        )

    def test_neural_routing_and_failed_logs(self):
        bank, ids = example()
        one = banks.single(bank.one)
        for arch in nets.Arch:
            info = nets.prepare(bank, arch)
            theta = nets.initialize(info, arch, ids)
            fitted = nets.forecast(info, arch, theta)
            bad = fitted.out.copy()
            bad[1] = np.nan
            delivery = issue.network(arch, bad, one, np.array([True, False, True]))
            for fee in (13, 14):
                if arch == nets.Arch.DIRECT:
                    target = plans.solve(
                        one, fee, decoder.reprice(fitted.out, one, fee).terms
                    ).code
                    with self.assertRaises(ValueError):
                        delivery.code(one, fee, View.COMPLETE)
                elif arch == nets.Arch.SINGLE:
                    target = plans.solve(fitted.out, fee).code
                    with self.assertRaises(ValueError):
                        delivery.code(one, fee, View.LOCAL)
                else:
                    d = decoder.reconcile(fitted.out, one)
                    target = plans.solve(one, fee, plans.quote(d.joint, fee)).code
                    local = plans.solve(one, fee, plans.quote(d.local, fee)).code
                    local[1] = 0
                    np.testing.assert_array_equal(
                        local, delivery.code(one, fee, View.LOCAL)
                    )
                target[1] = 0
                np.testing.assert_array_equal(
                    delivery.code(one, fee, issue.primary(arch)), target
                )
            with self.assertRaises(ValueError):
                issue.network(arch, bad, one, np.ones(3, bool))

    def test_shared_direct_uses_common_contrasts(self):
        a, b = [known(np.full((1, 2), 0.6)) for _ in range(2)]
        b[0] = b[0, :, :, [0, 2, 1]].transpose(1, 2, 0)
        s = issue.network(nets.Arch.DIRECT, np.zeros((1, 28, 9)), a, np.ones(1, bool))
        for fee in (13, 14):
            first = s.terms(a, fee, View.SHARED)
            second = s.terms(b, fee, View.SHARED)
            np.testing.assert_array_equal(first.first, second.first)
            if fee == 13:
                np.testing.assert_array_equal(first.branch, second.branch)
            else:
                self.assertAlmostEqual(np.max(abs(first.branch - second.branch)), 0.1)
