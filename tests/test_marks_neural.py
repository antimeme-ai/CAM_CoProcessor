"""Numerical checks on invented arrays only. No geometry or sensor service required."""

import unittest
from copy import deepcopy
from importlib.util import find_spec
from pathlib import Path
from tempfile import TemporaryDirectory

import numpy as np
from numpy.testing import assert_allclose, assert_array_equal

if find_spec("torch") is not None:
    import torch

    from scripts.marks import neural as n
else:
    torch = None


def records(size=1):
    rng = np.random.default_rng(42)
    bits = rng.integers(2, size=(size, 2, 7, 17), dtype="u1")
    t = rng.integers(17, size=(size, 8, 112, 17), dtype="u1")
    u = rng.integers(17, size=(size, 8, 112, 112, 4), dtype="u1")
    return bits, t, u


def direct():
    rng = np.random.default_rng(7)
    x = rng.random((9, 254), dtype=np.float32)
    y = rng.normal(size=(9, 7)).astype("f4")
    w = np.arange(1, 10)
    return x, y, w


def cross_entropy(logits, targets):
    scores = logits.detach().numpy().reshape(-1, 17).astype(float)
    expected = scores[np.arange(len(scores)), targets.numpy().ravel()]
    return np.mean(np.logaddexp.reduce(scores, axis=1) - expected)


@unittest.skipIf(torch is None, "optional torch")
class MarksNeuralTests(unittest.TestCase):
    def test_pair_coverage_request_axes_and_streams(self):
        bits, _, u = records(2)
        depth_rows = n._actions(bits, "cpu")
        self.assertEqual(tuple(depth_rows.shape), (2 * 896, 49))
        a = np.arange(u.size // 4).reshape(u.shape[:-1])
        ids = torch.tensor([a[0, 0, 0, 111], a[1, 3, 80, 31], a[1, 7, 111, 63]])
        first, second = n._positions(ids)
        for k, (i, h, f, g) in enumerate(zip(*np.unravel_index(ids.numpy(), a.shape))):
            for row, j in [(first[k], f), (second[k], g)]:
                slot, request = divmod(j, 16)
                expected = np.r_[
                    np.eye(7)[slot],
                    bits[i, h // 4, slot],
                    (request + 1) / 16,
                    np.eye(16)[request],
                    np.eye(8)[h],
                ]
                assert_array_equal(depth_rows[row], expected)
        for stream in (0, 1):
            draws = list(n._pairs(a.size, 71, stream, 393, "cpu"))
            self.assertEqual(len(draws), 393)
            for i in [0, 196]:
                assert_array_equal(torch.cat(draws[i : i + 196]).sort().values, np.arange(a.size))
            self.assertFalse(torch.equal(draws[0], draws[196]))
            rng = np.random.Generator(np.random.PCG64([71, stream]))
            assert_array_equal(draws[0], rng.permutation(a.size)[:1024])
        weights = np.array([3, 8, 2], dtype="u8")
        rng = np.random.Generator(np.random.PCG64([71, 2]))
        expected = np.repeat(np.arange(3), weights.astype(int))[rng.integers(13, size=512)]
        got = torch.cat(list(n._draws(weights, 71, 2, "cpu")))
        assert_array_equal(got, expected)

    def test_encoder_first_update_blank_and_population_scales(self):
        bits, t, u = records()
        expected = n.Encoder(23)
        model, stats = n.fit_encoder(bits, t, u, 23, steps=1)
        self.assertEqual(stats.steps, 1)
        self.assertGreater(stats.train_seconds, 0)
        self.assertGreaterEqual(stats.seconds, stats.train_seconds)
        ids = np.random.Generator(np.random.PCG64([23, 0])).permutation(100352)[:1024]
        losses = []
        for codec, raw in [
            (expected.t, t.reshape(-1, 17)[ids // 112]),
            (expected.u, u.reshape(-1, 4)[ids]),
        ]:
            padded = torch.tensor(np.vstack([raw, np.zeros_like(raw[:1])]))
            onehot = torch.eye(17)[padded.long()].flatten(1)
            logits = codec.decoder(codec.encoder(onehot)).reshape(len(padded), -1, 17)
            losses.append(cross_entropy(logits, padded))
            torch.nn.functional.cross_entropy(
                logits.flatten(0, 1), padded.long().flatten()
            ).backward()
        assert_allclose(stats.first, losses, atol=1e-6)
        for p, q in zip(expected.parameters(), model.parameters(), strict=True):
            step = 0.003 * p.grad / (p.grad.abs() + 1e-8)
            torch.testing.assert_close(q, p - step, rtol=2e-6, atol=1e-7)
        with torch.no_grad():
            for codec, raw in [(model.t, t), (model.u, u)]:
                z = codec.encode(torch.tensor(raw.reshape(-1, raw.shape[-1]))).numpy()
                assert_allclose(codec.center, np.mean(z, axis=0, dtype=float), atol=1e-6)
                assert_allclose(codec.scale, np.std(z, axis=0, dtype=float), atol=1e-6)
        const, stats = n.fit_encoder(bits, t * 0, u * 0, 23, steps=1)
        self.assertEqual(stats.constants, (16, 8))
        for codec in [const.t, const.u]:
            assert_array_equal(codec.scale, np.ones(len(codec.scale)))

    def test_three_terms_differentiation_and_decoder_isolation(self):
        gen = torch.Generator().manual_seed(7)
        x1, x2 = torch.rand(2, 6, 49, dtype=torch.float64, generator=gen)
        t = torch.randint(0, 17, (6, 17), generator=gen)
        u = torch.randint(0, 17, (6, 4), generator=gen)
        base = n.Encoder(53).double()
        base.t.scale.copy_(torch.arange(1.0, 17.0))
        base.u.scale.copy_(torch.arange(1.0, 9.0))
        reference = None
        for arm in (1, 2, 3, 4):
            net = n.Dynamics(arm, base if arm != 4 else None, 53).double()
            if arm != 4:
                self.assertIsNot(net.encoder, base)
                self.assertFalse(next(net.encoder.u.encoder.parameters()).requires_grad)
                self.assertEqual(next(net.encoder.t.decoder.parameters()).requires_grad, arm == 3)
                et = base.t.encode(t).detach()
                eu = base.u.encode(u).detach()
                blank = base.t.encode(t[:1] * 0).detach()
                if reference is None:
                    reference = net.first
                for p, q in zip(reference.parameters(), net.first.parameters(), strict=True):
                    self.assertTrue(torch.equal(p, q))
            else:
                et, eu = t.double() / 16, None
                blank = et[:1] * 0
            args = x1, x2, t, u, blank, et, eu
            z = net.first(torch.cat((x1, blank.expand(6, -1)), dim=1))
            memory = z
            if arm == 4:
                probs = z.view(6, 17, 17).softmax(-1)
                memory = (probs * torch.arange(17)).sum(-1) / 16
            teacher = net.second(torch.cat((x2, et), dim=1))
            free = net.second(torch.cat((x2, memory), dim=1))
            if arm == 1:
                wanted = [
                    ((a - b).abs() / codec.scale).mean().item()
                    for a, b, codec in [(z, et, base.t), (teacher, eu, base.u), (free, eu, base.u)]
                ]
            else:
                wanted = [
                    cross_entropy(v if arm == 4 else c.decoder(v), target)
                    for c, v, target in [(base.t, z, t), (base.u, teacher, u), (base.u, free, u)]
                ]
            terms = net.losses(*args)
            assert_allclose(terms.detach(), wanted, rtol=1e-10)
            bias = net.first[-1].bias
            teacher_grad = torch.autograd.grad(terms[1], bias, retain_graph=True)[0]
            self.assertEqual(float(teacher_grad.abs().max()), 0)
            for grad in torch.autograd.grad(
                terms[2], (bias, net.second[-1].bias), retain_graph=True
            ):
                self.assertGreater(grad.abs().max().item(), 1e-10)
            derivative = torch.autograd.grad(terms.mean(), bias)[0]
            j = int(derivative.abs().argmax())
            with torch.no_grad():
                samples = []
                for sign in [1, -1]:
                    bias[j] += sign * 1e-5
                    samples.append(net.losses(*args).mean().item())
                    bias[j] -= sign * 1e-5
            self.assertAlmostEqual(derivative[j].item(), (samples[0] - samples[1]) / 2e-5, places=8)

    def test_direct_losses_scores_and_ties(self):
        x, y, w = direct()
        y[0, :] = 4
        for head in [1, 2, 3]:
            target = np.tile(y, (1, 3)) / 8 + 0.5 if head == 1 else y
            net = n.Direct(head, 11)
            p = n.predict_direct(net, x)
            if head != 3:
                wanted = np.mean((p - target) ** 2)
            else:
                terms = []
                for pi, yi in zip(p, target):
                    for j in range(7):
                        for k in range(j):
                            d = yi[j] - yi[k]
                            terms.append(abs(d) * np.logaddexp(0.0, -np.sign(d) * (pi[j] - pi[k])))
                wanted = np.mean(terms)
            self.assertAlmostEqual(
                net.losses(torch.tensor(x), torch.tensor(target)).item(), wanted, places=6
            )
            learned, stats = n.fit_direct(head, x, target, w, 11, 0.001, steps=3)
            self.assertEqual(stats.steps, 3)
            many = np.tile(x[:1], (257, 1))
            predicted = n.predict_direct(learned, many)
            assert_array_equal(predicted, np.tile(n.predict_direct(learned, x[:1]), (257, 1)))
            self.assertEqual(predicted.dtype, np.float32)

    def test_numeric_round_trip_and_alias_swaps(self):
        b, t, u = records()
        t[:, :, [2, 5]] = t[:, :, :1]
        q = n.sources(n.Mode.EQUAL, t)
        expected = np.arange(112)
        expected[[0, 2, 5]] = [2, 5, 0]
        assert_array_equal(q, np.broadcast_to(expected, t.shape[:-1]))
        rot = n.sources(n.Mode.ROTATE, t)
        assert_array_equal(rot, np.broadcast_to((np.arange(112) + 16) % 112, t.shape[:-1]))
        base, _ = n.fit_encoder(b, t, u, 53, steps=2)
        saved = deepcopy(base)
        with TemporaryDirectory() as tmp:
            path = Path(tmp) / "model"
            for arm in [1, 2, 3, 4]:
                dyn, stats = n.fit_dynamics(
                    arm, b, t, u, 53, 0.001, None if arm == 4 else base, steps=2
                )
                self.assertEqual(len(stats.mean), 3)
                for p, p0 in zip(base.parameters(), saved.parameters(), strict=True):
                    self.assertTrue(torch.equal(p, p0))
                n.save(path, dyn)
                loaded = n.load(path)
                self.assertEqual(int(loaded.arm), arm)
                a, z = n.predict(dyn, b)
                self.assertEqual((a.shape, z.shape), (t.shape, u.shape))
                self.assertEqual((a.dtype, z.dtype), (np.uint8, np.uint8))
                a2, z2 = n.predict(loaded, np.repeat(b, 2, axis=0))
                assert_array_equal(a2, np.repeat(a, 2, axis=0))
                assert_array_equal(z2, np.repeat(z, 2, axis=0))
            x, _, _ = direct()
            direct_model = n.Direct(3, 53)
            n.save(path, direct_model)
            assert_array_equal(n.predict_direct(n.load(path), x), n.predict_direct(direct_model, x))
            n.save(path, base)
            with np.load(path, allow_pickle=False) as data:
                arrays = [data[k] for k in data.files]
            for p, q2 in zip(n.load(path).parameters(), base.parameters(), strict=True):
                self.assertTrue(torch.equal(p, q2))
            with path.open("wb") as file:
                np.savez(file, *arrays[:-1])
            with self.assertRaises(ValueError):
                n.load(path)

    def test_incoming_memory_only_and_reconstruction(self):
        bits, t, u = records()
        t[:, :, 2] = t[:, :, 0]
        base = n.Encoder(11)
        x = n._actions(bits, "cpu")
        with torch.no_grad():
            for arm in [1, 4]:
                net = n.Dynamics(arm, base if arm == 1 else None, 11)
                a, _ = n.predict(net, bits)
                ts = torch.tensor(t[0, 0])
                if arm == 1:
                    blank = base.t.encode(ts[:1] * 0)
                    rec_t, rec_u = n.predict(net, bits, mode=2, measured_t=t, measured_u=u)
                    expected = base.t.decoder(base.t.encode(ts)).reshape(112, 17, 17)
                    assert_array_equal(rec_t[0, 0], expected.argmax(-1))
                    expected = base.u.decoder(base.u.encode(torch.tensor(u[0, 0, 0])))
                    assert_array_equal(rec_u[0, 0, 0], expected.reshape(112, 4, 17).argmax(-1))
                else:
                    blank = torch.zeros(1, 17)
                first = net.first(torch.cat([x[:112], blank.expand(112, -1)], dim=1))
                for mode, j in [(0, 0), (1, 0), (3, 0), (4, 16), (5, 2)]:
                    arg = t if mode in (1, 5) else None
                    first_t, terminal = n.predict(net, bits, mode=mode, measured_t=arg)
                    assert_array_equal(first_t, t if mode == 1 else a)
                    if mode in (1, 3):
                        observed = torch.tensor(first_t[0, 0, :1])
                        memory = base.t.encode(observed) if arm == 1 else observed.float() / 16
                    elif arm == 1:
                        memory = first[j : j + 1]
                    else:
                        p = first[j].reshape(17, 17).softmax(-1)
                        memory = ((p * torch.arange(17)).sum(-1) / 16)[None]
                    second = net.second(torch.cat([x[:112], memory.expand(112, -1)], dim=1))
                    logits = base.u.decoder(second) if arm == 1 else second
                    assert_array_equal(terminal[0, 0, 0], logits.reshape(112, 4, 17).argmax(-1))

    def test_failures_and_exact_first_maximum(self):
        bits, t, u = records()
        x, y, w = direct()
        with self.assertRaises(ValueError):
            n.fit_encoder(bits * 2, t, u, 1, steps=1)
        with self.assertRaises(ValueError):
            n.fit_encoder(bits, t, u + 1, 1, steps=1)
        with self.assertRaises(ValueError):
            n.fit_direct(2, x, y, w * 0, 11, 0.003, steps=1)
        with self.assertRaises(ValueError):
            n.fit_direct(1, x, np.tile(y, (1, 3)), w, 11, 0.003, steps=1)
        with self.assertRaises(ValueError):
            n.fit_direct(2, x, y, w, 11, 0.003, steps=0)
        y[0, 0] = np.nan
        with self.assertRaises(FloatingPointError):
            n.fit_direct(2, x, y, w, 11, 0.003, steps=1)
        net = n.Dynamics(4, None, 1)
        with self.assertRaises(ValueError):
            n.predict(net, bits, measured_t=t)
        with self.assertRaises(ValueError):
            n.predict(net, bits, mode=1)
        with self.assertRaises(ValueError):
            n.predict(net, bits, mode=2, measured_t=t, measured_u=u)
        with torch.no_grad():
            for p in net.parameters():
                p.zero_()
            for layer in (net.first, net.second):
                layer[-1].bias.view(-1, 17)[:, [1, 15]] = 5
            a, z = n.predict(net, bits)
            self.assertTrue((a == 1).all() and (z == 1).all())
            net.first[-1].bias[0] = float("nan")
            with self.assertRaises(FloatingPointError):
                n.predict(net, bits)

    @unittest.skipUnless(torch is not None and torch.cuda.is_available(), "no CUDA runtime")
    def test_accelerator_smoke(self):
        b, t, u = records()
        x, y, w = direct()
        cpu, s1 = n.fit_encoder(b, t, u, 11, steps=2)
        gpu, s2 = n.fit_encoder(b, t, u, 11, "cuda:0", steps=2)
        assert_allclose(s1.mean, s2.mean, rtol=1e-5)
        for arm in [1, 2, 3, 4]:
            args = arm, b, t, u, 11, 0.001, cpu if arm != 4 else None
            a, sa = n.fit_dynamics(*args, steps=2)
            z, sz = n.fit_dynamics(*args, "cuda:0", steps=2)
            assert_allclose(sa.mean, sz.mean, rtol=5e-5)
            for p, q in zip(a.parameters(), z.parameters(), strict=True):
                torch.testing.assert_close(p, q, atol=5e-5, rtol=1e-3)
            t_gpu, u_gpu = n.predict(z, b, "cuda:0")
            self.assertEqual((t_gpu.shape, u_gpu.shape), (t.shape, u.shape))
        cpu, _ = n.fit_direct(3, x, y, w, 11, 0.003, steps=2)
        gpu, _ = n.fit_direct(3, x, y, w, 11, 0.003, "cuda:0", steps=2)
        assert_allclose(n.predict_direct(cpu, x), n.predict_direct(gpu, x, "cuda:0"), atol=1e-5)

    def test_graph_requires_cuda(self):
        with self.assertRaises(ValueError):
            n.fit_encoder(*records(), 37, steps=1, graph=True)

    @unittest.skipUnless(torch is not None and torch.cuda.is_available(), "no CUDA runtime")
    def test_graph_matches_eager_across_epochs(self):
        bits, t, u = records()
        x, y, weights = direct()

        def compare(steps, fit, *args):
            ordinary, a = fit(*args, device="cuda:0", steps=steps)
            replay, b = fit(*args, device="cuda:0", steps=steps, graph=True)
            self.assertEqual((a.steps, b.steps), (steps, steps))
            self.assertEqual(a.graph_seconds, 0)
            self.assertGreater(b.graph_seconds, 0)
            self.assertGreaterEqual(b.setup_seconds, b.graph_seconds)
            self.assertEqual((a.first, a.last, a.mean), (b.first, b.last, b.mean))
            for p, q in zip(
                ordinary.state_dict().values(), replay.state_dict().values(), strict=True
            ):
                self.assertTrue(torch.equal(p, q))
            self.assertTrue(all(p.grad is None for p in replay.parameters()))
            return replay

        base = compare(12, n.fit_encoder, bits, t, u, 37)
        for arm in [1, 2, 3, 4]:
            compare(
                101 if arm == 1 else 12,
                n.fit_dynamics,
                arm,
                bits,
                t,
                u,
                37,
                0.001,
                None if arm == 4 else base,
            )
        for head in [1, 2, 3]:
            labels = np.tile(y, (1, 3)) / 8 + 0.5 if head == 1 else y
            compare(1 if head == 1 else 12, n.fit_direct, head, x, labels, weights, 37, 0.001)

    @unittest.skipUnless(torch is not None and torch.cuda.is_available(), "no CUDA runtime")
    def test_graph_reuses_device_workspace(self):
        x, y, weights = direct()

        def allocated():
            n.fit_direct(2, x, y, weights, 37, 0.001, "cuda:0", steps=1, graph=True)
            return torch.cuda.memory_allocated(0)

        first = allocated()
        self.assertLessEqual(allocated(), first)
