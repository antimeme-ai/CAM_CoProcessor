"""Numerical layers for Marks. The network has no observation or planning API."""

from contextlib import contextmanager
from copy import deepcopy
from enum import IntEnum

import numpy as np
import torch
from torch import nn
from torch.nn import functional as F


class Arm(IntEnum):
    JEPA = 1
    DEPTH = 2
    ADAPTIVE = 3
    WIDE = 4


class Head(IntEnum):
    FRACTIONS = 1
    REGRESSION = 2
    RANKING = 3


@contextmanager
def _generator(seed, stream):
    # Linear's default initializer also draws. Leave the caller's CPU stream alone.
    with torch.random.fork_rng(devices=[]):
        key = np.random.SeedSequence([seed, stream]).generate_state(1, np.uint64)
        yield torch.Generator(device="cpu").manual_seed(int(key[0]))


def _layers(rng, inputs, *sizes):
    modules = []
    for outputs in sizes:
        if modules:
            modules.append(nn.SiLU())
        layer = nn.Linear(inputs, outputs, device="cpu", dtype=torch.float32)
        nn.init.xavier_uniform_(layer.weight, generator=rng)
        nn.init.zeros_(layer.bias)
        modules.append(layer)
        inputs = outputs
    return nn.Sequential(*modules)


def _depth_loss(logits, labels):
    # Mean across records and fields, independent of the number of fields.
    return F.cross_entropy(logits.reshape(-1, 17), labels.long().reshape(-1))


class _Codec(nn.Module):
    def __init__(self, rng, fields, width):
        super().__init__()
        self.encoder = _layers(rng, fields * 17, 64, width)
        self.decoder = _layers(rng, width, 64, fields * 17)
        self.register_buffer("center", torch.zeros(width, dtype=torch.float32))
        self.register_buffer("scale", torch.ones(width, dtype=torch.float32))
        self.register_buffer("classes", torch.arange(17), persistent=False)

    def encode(self, records):
        hot = records.unsqueeze(-1) == self.classes
        return self.encoder(hot.flatten(-2).to(self.scale.dtype))

    def reconstruction(self, records):
        blank = records.new_zeros((1, records.shape[-1]))
        padded = torch.cat((records, blank))
        return _depth_loss(self.decoder(self.encode(padded)), padded)


class Encoder(nn.Module):
    """Two independent categorical autoencoders, fitted in the same update."""

    def __init__(self, seed):
        super().__init__()
        with _generator(seed, 3) as rng:
            self.t = _Codec(rng, 17, 16)
            self.u = _Codec(rng, 4, 8)

    def losses(self, t, u):
        return torch.stack((self.t.reconstruction(t), self.u.reconstruction(u)))


class Dynamics(nn.Module):
    """Each step takes a 49-entry command and the preceding memory only."""

    def __init__(self, arm, encoder, seed):
        super().__init__()
        self.arm = Arm(arm)
        wide = self.arm == Arm.WIDE
        if not wide and not isinstance(encoder, Encoder):
            raise ValueError("the latent arms require fitted record encoders")
        self.encoder = None if wide else deepcopy(encoder).requires_grad_(False)
        if self.arm == Arm.ADAPTIVE:
            for codec in (self.encoder.t, self.encoder.u):
                codec.decoder.requires_grad_(True)
        width = 128 if wide else 64
        inputs = 49 + (17 if wide else 16)
        with _generator(seed, 4) as rng:
            self.first = _layers(rng, inputs, width, width, 289 if wide else 16)
            self.second = _layers(rng, inputs, width, width, 68 if wide else 8)
        self.register_buffer("depths", torch.arange(17, dtype=torch.float32), persistent=False)

    def teacher(self, t):
        if self.encoder is None:
            return t.to(self.depths.dtype) / 16
        return self.encoder.t.encode(t)

    def memory(self, z):
        if self.encoder is not None:
            return z
        probs = z.unflatten(-1, (17, 17)).softmax(-1)
        return (probs * self.depths).sum(-1) / 16

    def first_logits(self, z):
        return z if self.encoder is None else self.encoder.t.decoder(z)

    def second_logits(self, z):
        return z if self.encoder is None else self.encoder.u.decoder(z)

    def losses(self, x1, x2, t, u, blank, et, eu):
        z = self.first(torch.cat((x1, blank.expand(len(x1), -1)), dim=-1))
        teacher = self.second(torch.cat((x2, et), dim=-1))
        # Never detach z. The free continuation also trains the first predictor.
        free = self.second(torch.cat((x2, self.memory(z)), dim=-1))
        if self.arm == Arm.JEPA:
            s1, s2 = self.encoder.t.scale, self.encoder.u.scale
            a = ((z - et).abs() / s1).mean()
            b = ((teacher - eu).abs() / s2).mean()
            c = ((free - eu).abs() / s2).mean()
        else:
            a = _depth_loss(self.first_logits(z), t)
            b = _depth_loss(self.second_logits(teacher), u)
            c = _depth_loss(self.second_logits(free), u)
        return torch.stack((a, b, c))


class Direct(nn.Module):
    """Predict pre-scaled support fractions or the seven active price scores."""

    def __init__(self, head, seed):
        super().__init__()
        self.head = Head(head)
        outputs = 21 if self.head == Head.FRACTIONS else 7
        with _generator(seed, 5) as rng:
            self.net = _layers(rng, 254, 128, 128, outputs)
        self.register_buffer("pairs", torch.triu_indices(7, 7, offset=1), persistent=False)

    def forward(self, x):
        return self.net(x)

    def losses(self, x, target):
        scores = self(x)
        if self.head == Head.RANKING:
            i, j = self.pairs
            delta = target[:, i] - target[:, j]
            margin = (scores[:, i] - scores[:, j]) * delta.sign()
            # Ties have zero weight and still occupy one of the 21 places.
            loss = (delta.abs() * F.softplus(-margin)).mean()
        else:
            loss = F.mse_loss(scores, target)
        return loss.reshape(1)
