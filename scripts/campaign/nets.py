"""Independent NumPy reload of the small campaign networks."""

from dataclasses import dataclass
from enum import IntEnum
from math import sqrt
from typing import NamedTuple

import numpy as np

from . import decoder, spectrum
from .layout import COUNTS
from .streams import Purpose, stream


class Arch(IntEnum):
    JEPA7 = 0
    JEPA2 = 1
    JEPA9 = 2
    FIXED = 3
    SVD = 4
    CATEGORICAL = 5
    DIRECT = 6
    SINGLE = 7

    @property
    def width(self):
        return (7, 2, 9, 7, 7, 7, 9, 6)[self]

    @property
    def aligned(self):
        return self <= Arch.SVD

    @property
    def size(self):
        return 768 + 25 * self.width + (21 * self.width if self < Arch.DIRECT else 0)

    @property
    def trainable(self):
        return self.size - (147 if self in (Arch.FIXED, Arch.SVD) else 0)


class Samples(NamedTuple):
    x: np.ndarray
    p: np.ndarray
    c: np.ndarray
    y: np.ndarray
    valid: np.ndarray


def histories(arch):
    return COUNTS[: 84 if Arch(arch) == Arch.SINGLE else 28] / 3


def prepare(bank, arch):
    """Use only the relevant bank. An invalid fit never supplies decisions."""
    arch = Arch(arch)
    raw, shape = (bank.one, (84, 6)) if arch == Arch.SINGLE else (bank.pair, (28, 21))
    a = np.ascontiguousarray(raw, dtype=np.float64)
    if a.shape[1:] != shape or not a.size:
        raise ValueError("use a batch of smoothed assignment banks")
    with np.errstate(over="ignore", invalid="ignore"):
        valid = np.isfinite(a.sum((1, 2))) & (a > 0).all((1, 2))
    clean = np.where(valid[:, None, None], a, 1.0)
    p = clean / clean.sum((1, 2), keepdims=True)
    valid &= (p > 0).all((1, 2))
    p[~valid] = 1.0 / np.prod(shape)
    c = p.sum(1)
    x = np.broadcast_to(histories(arch), (len(p), len(p[0]), 6)).copy()
    y = (
        decoder.signed(p / p.sum(-1, keepdims=True))
        if arch == Arch.DIRECT
        else np.empty((len(x), 0))
    )
    return Samples(x, p, c, y, valid)


class Layers(NamedTuple):
    layer1: np.ndarray
    shift1: np.ndarray
    layer2: np.ndarray
    shift2: np.ndarray
    layer3: np.ndarray
    shift3: np.ndarray
    target: np.ndarray


def unpack(theta, arch):
    """View one fit per row. Also works on differentiable tensors."""
    arch = Arch(arch)
    if theta.ndim != 2 or len(theta) == 0 or theta.shape[1] != arch.size:
        raise ValueError("wrong number of parameters")
    n, d = len(theta), arch.width
    at = 768 + 24 * d
    return Layers(
        theta[:, :144].reshape(n, 6, 24),
        theta[:, None, 144:168],
        theta[:, 168:744].reshape(n, 24, 24),
        theta[:, None, 744:768],
        theta[:, 768:at].reshape(n, 24, d),
        theta[:, None, at : at + d],
        theta[:, at + d :].reshape(n, -1, d),
    )


def initialize(info, arch, ids):
    """Identical shared shapes on the same fit and start. Zero biases."""
    arch = Arch(arch)
    keys = np.asarray(ids)
    if (
        keys.shape != (len(info.x), 5)
        or keys.dtype.kind not in "iu"
        or np.any(keys < 0)
    ):
        raise ValueError("expected split, family, task, repeat and start")
    theta = np.zeros((len(keys), arch.size))
    w = unpack(theta, arch)
    matrices = [w.layer1, w.layer2, w.layer3]
    if arch == Arch.SVD:
        w.target[:] = spectrum.fit(info.p, normalized=True).z[:, :, :7]
    elif arch < Arch.DIRECT:
        matrices.append(w.target)
    for i, key in enumerate(keys):
        rng = stream(Purpose.WEIGHTS, *key.tolist())
        for matrix in matrices:
            m, n = matrix.shape[1:]
            limit = sqrt(6 / (m + n))
            matrix[i] = rng.uniform(-limit, limit, size=(m, n))
    return theta


def _whiten(target, c):
    a = target - c[:, None] @ target
    covariance = a.swapaxes(1, 2) @ (c[:, :, None] * a)

    def solve(x, y):
        return np.linalg.solve(np.linalg.cholesky(x), y.swapaxes(-1, -2)).swapaxes(
            -1, -2
        )

    try:
        return solve(covariance, a)
    except np.linalg.LinAlgError:
        # Keep the failure local, even on a backend which rejects a
        # whole batch if just one matrix lacks a Cholesky factor.
        z = np.zeros_like(target)
        for i in range(len(a)):
            try:
                z[i] = solve(covariance[i], a[i])
            except np.linalg.LinAlgError:
                continue
        return z


def _silu(x):
    return x * np.exp(-np.logaddexp(0.0, -x))


def _logsoftmax(x):
    a = x - x.max(-1, keepdims=True)
    return a - np.log(np.exp(a).sum(-1, keepdims=True))


@dataclass(frozen=True)
class Inference:
    out: np.ndarray
    f: np.ndarray
    z: np.ndarray
    center: np.ndarray
    white: np.ndarray
    valid: np.ndarray
    log_probability: np.ndarray | None


def apply(arch, theta, c):
    """Answer every history from just weights and their outcome frequencies."""
    arch = Arch(arch)
    theta, c = np.asarray(theta, float), np.asarray(c, float)
    if c.shape != (len(theta), 6 if arch == Arch.SINGLE else 21):
        raise ValueError("missing column masses")
    valid = (
        np.isfinite(theta).all(1)
        & np.isfinite(c).all(1)
        & (c > 0).all(1)
        & (np.abs(c.sum(1) - 1) <= 1.0e-11)
    )
    c = np.where(valid[:, None], c, 1.0 / c.shape[1])
    w = unpack(np.where(valid[:, None], theta, 0), arch)
    with np.errstate(over="ignore", invalid="ignore", divide="ignore"):
        h1 = _silu(histories(arch) @ w.layer1 + w.shift1)
        h2 = _silu(h1 @ w.layer2 + w.shift2)
        f = h2 @ w.layer3 + w.shift3
        logp = None
        z = w.target
        center = white = np.zeros(len(theta))
        if arch.aligned:
            if arch != Arch.SVD:
                z = _whiten(w.target, c)
            center = np.abs(c[:, None] @ z).max((1, 2))
            white = np.abs(
                z.swapaxes(1, 2) @ (c[:, :, None] * z) - np.eye(arch.width)
            ).max((1, 2))
            valid &= (center <= 1.0e-10) & (white <= 1.0e-10)
            out = c[:, None] * (1 + f @ z.swapaxes(1, 2))
            valid &= (np.abs(out.sum(-1) - 1) <= 1.0e-10).all(1)
        elif arch == Arch.CATEGORICAL:
            logp = _logsoftmax(np.log(c[:, None]) + f @ z.swapaxes(1, 2))
            out = np.exp(logp)
        elif arch == Arch.SINGLE:
            logp = _logsoftmax(f.reshape(len(f), 84, 2, 3))
            out = np.exp(logp)
        else:
            out = f
    valid &= np.isfinite(out.reshape(len(out), -1)).all(1)
    out[~valid] = 0
    return Inference(out, f, z, center, white, valid, logp)


class Forecast(NamedTuple):
    out: np.ndarray
    f: np.ndarray
    z: np.ndarray
    center: np.ndarray
    white: np.ndarray
    valid: np.ndarray
    loss: np.ndarray


def forecast(info, arch, theta):
    """Reload a fit and score it against its training assignments."""
    arch = Arch(arch)
    a = apply(arch, theta, info.c)
    p = info.p
    r = p.sum(2, keepdims=True)
    with np.errstate(divide="ignore", invalid="ignore", over="ignore"):
        if arch.aligned:
            loss = (p * ((a.f[:, :, None] - a.z[:, None]) ** 2).sum(-1)).sum((1, 2))
        elif arch == Arch.DIRECT:
            loss = (r * (a.out - info.y) ** 2).sum((1, 2))
        else:
            loss = -(p * a.log_probability.reshape(p.shape)).sum((1, 2))
    valid = a.valid & info.valid & np.isfinite(loss)
    return Forecast(a.out, a.f, a.z, a.center, a.white, valid, loss)
