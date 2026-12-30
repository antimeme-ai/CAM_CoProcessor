"""Full-batch independent optimizations on paid campaign assignments."""

import os
from dataclasses import dataclass
from time import perf_counter

import numpy as np
import torch
from torch.nn.functional import log_softmax, silu

from . import nets
from .nets import Arch


def setup(device):
    device = torch.device(device)
    if device.type not in ("cpu", "cuda"):
        raise ValueError("use CPU or CUDA in double precision")
    if device.type == "cuda":
        os.environ.setdefault("CUBLAS_WORKSPACE_CONFIG", ":4096:8")
        torch.cuda.set_device(device.index if device.index is not None else 0)
    torch.use_deterministic_algorithms(True)
    torch.backends.cuda.matmul.allow_tf32 = False
    torch.backends.cudnn.allow_tf32 = False
    torch.set_num_threads(1)
    return device


def tensors(info, device):
    return nets.Samples(*(torch.as_tensor(v, device=device) for v in info))


def forward(a, arch, theta):
    """Sum only within each task here. Return a per-fit objective and status."""
    arch = Arch(arch)
    if (
        theta.dtype != torch.float64
        or a.p.dtype != torch.float64
        or len(theta) != len(a.p)
    ):
        raise ValueError("a double precision fit per bank is required")
    w = nets.unpack(theta, arch)
    h = silu(a.x @ w.layer1 + w.shift1)
    h = silu(h @ w.layer2 + w.shift2)
    f = h @ w.layer3 + w.shift3
    r = a.p.sum(2, keepdim=True)
    valid = a.valid
    center = white = a.c.new_zeros(len(f))
    z = w.target
    if arch.aligned:
        c = a.c.unsqueeze(2)
        identity = torch.eye(arch.width, device=f.device, dtype=f.dtype)
        if arch in (Arch.FIXED, Arch.SVD):
            z = z.detach()
        if arch != Arch.SVD:
            z = z - c.transpose(1, 2) @ z
            cov = z.transpose(1, 2) @ (c * z)
            valid = valid & torch.isfinite(cov).all((1, 2))
            # Never invert a singular factor. Preserve a permanent failure
            # bit for this fit. Other rows still have their own gradients.
            good = torch.where(valid[:, None, None], cov, identity)
            chol, status = torch.linalg.cholesky_ex(good)
            valid = valid & (status == 0)
            factor = torch.where(valid[:, None, None], chol, identity)
            z = torch.linalg.solve_triangular(
                factor, z.transpose(1, 2), upper=False
            ).transpose(1, 2)
        with torch.no_grad():
            center = (c.transpose(1, 2) @ z).abs().amax((1, 2))
            white = (z.transpose(1, 2) @ (c * z) - identity).abs().amax((1, 2))
            valid = valid & (center <= 1.0e-10) & (white <= 1.0e-10)
        out = a.c[:, None] * (1 + f @ z.transpose(1, 2))
        valid = valid & ((out.detach().sum(2) - 1).abs() <= 1.0e-10).all(1)
        # Expanded sum of squared distances. Keep gradients through the
        # target norm as well as through the cross term.
        loss = (r * f.square() - 2 * f * (a.p @ z)).sum((1, 2)) + (c * z.square()).sum(
            (1, 2)
        )
    elif arch == Arch.DIRECT:
        out = f
        loss = (r * (f - a.y).square()).sum((1, 2))
    else:
        logits = (
            a.c[:, None].log() + f @ z.transpose(1, 2)
            if arch == Arch.CATEGORICAL
            else f.reshape(len(f), 84, 2, 3)
        )
        logq = log_softmax(logits, dim=-1)
        out = logq.exp()
        loss = -(a.p * logq.reshape_as(a.p)).sum((1, 2))
    valid = (
        valid
        & torch.isfinite(loss)
        & torch.isfinite(out.detach().reshape(len(f), -1)).all(1)
    )
    return nets.Forecast(out, f, z, center, white, valid, loss)


@dataclass(frozen=True)
class Snapshot:
    steps: int
    theta: np.ndarray
    pred: nets.Forecast
    seconds: float


def _sync(device):
    if device.type == "cuda":
        torch.cuda.synchronize(device)


def train(info, arch, init, device, rate, steps):
    """Fit independent rows. The reported durations include optimizer setup,
    transfers and measurement at requested checkpoints. Initialize before timing.
    """
    arch = Arch(arch)
    device = torch.device(device)
    if (
        not np.isfinite(rate)
        or rate <= 0
        or not len(steps)
        or any(not isinstance(i, (int, np.integer)) or i < 1 for i in steps)
        or tuple(steps) != tuple(sorted(set(steps)))
    ):
        raise ValueError("expected a positive rate and increasing checkpoints")
    if init.shape != (len(info.x), arch.size):
        raise ValueError("one weight vector per fit")
    _sync(device)
    start = perf_counter()
    a = tensors(info, device)
    init_good = np.isfinite(init).all(1)
    live = a.valid & torch.as_tensor(init_good, device=device)
    theta = torch.tensor(
        np.where(init_good[:, None], init, 0),
        dtype=torch.float64,
        device=device,
        requires_grad=True,
    )
    opt = torch.optim.Adam(
        [theta],
        lr=rate,
        betas=(0.9, 0.999),
        eps=1.0e-8,
        weight_decay=0.0,
        foreach=False,
        fused=False,
    )
    checkpoints = []
    for i in range(1, steps[-1] + 1):
        opt.zero_grad(set_to_none=True)
        ans = forward(a, arch, theta)
        live = live & ans.valid
        torch.where(live, ans.loss, 0.0).sum().backward()
        with torch.no_grad():
            live = live & torch.isfinite(theta.grad).all(1)
            theta.grad.masked_fill_(~live[:, None], 0)
            opt.step()
            live = live & torch.isfinite(theta).all(1)
            theta.masked_fill_(~live[:, None], 0)
            if i in steps:
                pred = forward(a, arch, theta)
                live = live & pred.valid
                result = nets.Forecast(*(x.cpu().numpy().copy() for x in pred))
                result.valid[:] = live.cpu().numpy()
                result.out[~result.valid] = 0
                state = theta.cpu().numpy().copy()
                _sync(device)
                checkpoints.append(
                    Snapshot(int(i), state, result, perf_counter() - start)
                )
    return tuple(checkpoints)
