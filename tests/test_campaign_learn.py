"""Differentiate through both sides and keep every fit independent."""

import unittest
from importlib.util import find_spec

import numpy as np

from scripts.campaign import banks, decoder, nets, plans
from tests.test_campaign_nets import example

if find_spec("torch") is not None:
    import torch

    from scripts.campaign import learn


def actions(one, arch, out, fee):
    if arch == nets.Arch.SINGLE:
        return plans.solve(out, fee).code
    terms = (
        decoder.reprice(out, one, fee).terms
        if arch == nets.Arch.DIRECT
        else plans.quote(decoder.reconcile(out, one).joint, fee)
    )
    return plans.solve(one, fee, terms).code


@unittest.skipUnless(find_spec("torch") is not None, "requires PyTorch")
class Differentiation(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        learn.setup("cpu")

    def test_alignment_and_probability_gradient_identity(self):
        bank, ids = example()
        for arch in (nets.Arch.JEPA2, nets.Arch.JEPA7, nets.Arch.JEPA9):
            sample = nets.prepare(bank, arch)
            a = learn.tensors(sample, "cpu")
            init = nets.initialize(sample, arch, ids)
            w = torch.tensor(init, requires_grad=True)
            result = learn.forward(a, arch, w)
            p, c = a.p, a.c[:, None]
            r = p.sum(2, keepdim=True)
            dx = (r * (p / r - result.out).square() / c).sum((1, 2))
            norm = ((p - r * c).square() / r / c).sum((1, 2))
            other = arch.width - norm + dx
            torch.testing.assert_close(result.loss, other, rtol=0.0, atol=2.0e-14)
            grad = torch.autograd.grad(result.loss.sum(), w, retain_graph=True)[0]
            alt = torch.autograd.grad(other.sum(), w)[0]
            torch.testing.assert_close(grad, alt, rtol=1.0e-10, atol=1.0e-13)
            for segment in (
                slice(0, 768),
                slice(768, arch.size - 21 * arch.width),
                slice(-21 * arch.width, None),
            ):
                direction = np.zeros_like(init)
                g = grad.numpy()[:, segment]
                self.assertGreater(np.linalg.norm(g, axis=1).min(), 1.0e-6)
                direction[:, segment] = g / np.linalg.norm(g, axis=1, keepdims=True)

                def loss(x, init=init, arch=arch, sample=sample, direction=direction):
                    return nets.forecast(sample, arch, init + x * direction).loss

                delta = 2.0e-6
                slope = (loss(delta) - loss(-delta)) / (2 * delta)
                np.testing.assert_allclose(
                    slope, np.linalg.norm(g, axis=1), rtol=1.0e-6, atol=5.0e-9
                )

    def test_every_head_matches_numpy_and_one_adam_step(self):
        bank, ids = example()
        rate = 0.003
        for arch in nets.Arch:
            info = nets.prepare(bank, arch)
            init = nets.initialize(info, arch, ids)
            w = torch.tensor(init, requires_grad=True)
            ans = learn.forward(learn.tensors(info, "cpu"), arch, w)
            cpu = nets.forecast(info, arch, init)
            np.testing.assert_allclose(ans.out.detach().numpy(), cpu.out, atol=1.0e-13)
            np.testing.assert_allclose(
                ans.loss.detach().numpy(), cpu.loss, atol=1.0e-13
            )
            grad = torch.autograd.grad(ans.loss.sum(), w)[0].numpy()
            step = learn.train(info, arch, init, "cpu", rate, (1,))[0]
            expected = init - rate * grad / (np.abs(grad) + 1.0e-8)
            np.testing.assert_allclose(step.theta, expected, rtol=1.0e-12, atol=1.0e-14)
            self.assertTrue(step.pred.valid.all())
            if arch in (nets.Arch.FIXED, nets.Arch.SVD):
                np.testing.assert_array_equal(init[:, 943:], step.theta[:, 943:])
            elif arch < nets.Arch.DIRECT:
                self.assertGreater(
                    np.linalg.norm((step.theta - init)[:, -21 * arch.width :]), 1.0e-7
                )

    def test_singular_nan_and_invalid_banks_are_isolated(self):
        bank, ids = example(5)
        arch = nets.Arch.JEPA7
        bank.pair[3, 0, 0] = np.inf
        info = nets.prepare(bank, arch)
        init = nets.initialize(info, arch, ids)
        nets.unpack(init, arch).target[1] = 0
        init[2, 0] = np.nan
        for device in ["cpu"] + (["cuda:0"] if torch.cuda.is_available() else []):
            learn.setup(device)
            batch = learn.train(info, arch, init, device, 0.01, (2, 11))
            self.assertEqual([x.steps for x in batch], [2, 11])
            for i in [0, 4]:
                alone = nets.prepare(
                    banks.Bank(bank.one[i : i + 1], bank.pair[i : i + 1]), arch
                )
                solo = learn.train(alone, arch, init[i : i + 1], device, 0.01, (11,))[0]
                for snapshot in batch:
                    np.testing.assert_array_equal(
                        snapshot.pred.valid, [True, False, False, False, True]
                    )
                    self.assertTrue(np.isfinite(snapshot.pred.out).all())
                np.testing.assert_allclose(
                    batch[-1].theta[i], solo.theta[0], rtol=1.0e-10, atol=1.0e-12
                )
                np.testing.assert_allclose(
                    batch[-1].pred.out[i], solo.pred.out[0], rtol=1.0e-10, atol=1.0e-12
                )

    def test_checkpoint_reload_and_decisions(self):
        bank, ids = example(6)
        single = banks.single(bank.one)
        for device in ["cpu"] + (["cuda:0"] if torch.cuda.is_available() else []):
            learn.setup(device)
            for arch in nets.Arch:
                info = nets.prepare(bank, arch)
                init = nets.initialize(info, arch, ids)
                snapshots = learn.train(info, arch, init, device, 0.01, (1, 16))
                for step in snapshots:
                    cpu = nets.forecast(info, arch, step.theta)
                    self.assertTrue(cpu.valid.all() and step.pred.valid.all())
                    np.testing.assert_allclose(cpu.loss, step.pred.loss, atol=1.0e-12)
                    np.testing.assert_allclose(
                        cpu.out, step.pred.out, rtol=1.0e-11, atol=1.0e-13
                    )
                    for fee in (13, 14):
                        np.testing.assert_array_equal(
                            actions(single, arch, cpu.out, fee),
                            actions(single, arch, step.pred.out, fee),
                        )
                self.assertLess(
                    snapshots[1].pred.loss.mean(), snapshots[0].pred.loss.mean()
                )
                self.assertGreaterEqual(snapshots[1].seconds, snapshots[0].seconds)

    def test_invalid_budget(self):
        bank, ids = example()
        arch = nets.Arch.SINGLE
        info = nets.prepare(bank, arch)
        init = nets.initialize(info, arch, ids)
        for rate, steps in [
            (0.001, (0,)),
            (np.nan, (3,)),
            (-1, (2,)),
            (0.01, (2, 1)),
            (0.01, (1, 1)),
        ]:
            with self.assertRaises(ValueError):
                learn.train(info, arch, init, "cpu", rate, steps)

    def test_log_loss_stays_finite_when_output_underflows(self):
        learn.setup("cpu")
        bank, ids = example()
        for arch in (nets.Arch.SINGLE, nets.Arch.CATEGORICAL):
            info = nets.prepare(bank, arch)
            init = nets.initialize(info, arch, ids)
            w = nets.unpack(init, arch)
            w.shift3[0, 0, 0] = -1000.0
            if arch == nets.Arch.CATEGORICAL:
                w.target[0] = 0
                w.target[0, 0, 0] = 1.0
            fit = learn.train(info, arch, init, "cpu", 0.003, (1,))[0]
            x = nets.forecast(info, arch, fit.theta)
            self.assertEqual(x.out[0].min(), 0.0)
            self.assertTrue(fit.pred.valid.all())
            np.testing.assert_array_equal(x.valid, fit.pred.valid)
            np.testing.assert_allclose(x.loss, fit.pred.loss, atol=1.0e-12)
