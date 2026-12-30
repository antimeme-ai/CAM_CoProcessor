"""Initialize from paid banks and check a delivered forecast independently."""

from dataclasses import dataclass
from time import perf_counter

import numpy as np

from . import banks, issue, nets
from .layout import ACTIVE


@dataclass(frozen=True)
class Starts:
    ids: np.ndarray
    bank: banks.Bank
    common: np.ndarray

    def prepare(self, arch):
        start = perf_counter()
        info = nets.prepare(self.bank, arch)
        init = nets.initialize(info, arch, self.ids)
        return info, init, perf_counter() - start


def starts(bank, ids):
    """Expand each training log into three starts, with start fastest."""
    ids = np.asarray(ids)
    n = len(bank.one)
    if ids.shape != (n, 4) or ids.dtype.kind not in "iu" or len(bank.pair) != n:
        raise ValueError("use one address per log")
    keys = np.column_stack(
        (ids.astype(np.int64).repeat(3, 0), np.tile(np.arange(3), n))
    )
    x = banks.Bank(bank.one.repeat(3, 0), bank.pair.repeat(3, 0))
    return Starts(keys, x, banks.single(x.one))


@dataclass(frozen=True)
class Delivery:
    actions: np.ndarray
    changed: np.ndarray
    active: np.ndarray
    seconds: float


@dataclass(frozen=True)
class Check:
    arch: nets.Arch
    cpu: nets.Forecast
    device: nets.Forecast
    valid: np.ndarray
    error: np.ndarray
    reload_seconds: float

    def plan(self, common, fees, variants):
        def decisions(out):
            model = issue.network(self.arch, out, common, self.valid)
            return np.stack(
                [
                    np.stack([model.code(common, f, v) for v in variants], axis=1)
                    for f in fees
                ],
                axis=1,
            )

        t = perf_counter()
        actions = decisions(self.cpu.out)
        seconds = perf_counter() - t
        diff = actions != decisions(self.device.out)
        return Delivery(actions, diff.sum(-1), diff[..., ACTIVE].sum(-1), seconds)


def replay(info, arch, theta, device):
    """No checkpoint is usable on its parameters alone after a failed fit."""
    start = perf_counter()
    cpu = nets.forecast(info, arch, theta)
    elapsed = perf_counter() - start
    valid = cpu.valid & device.valid
    error = np.abs(cpu.out - device.out).reshape(len(valid), -1).max(1)
    error[~valid] = np.nan
    return Check(nets.Arch(arch), cpu, device, valid, error, elapsed)
