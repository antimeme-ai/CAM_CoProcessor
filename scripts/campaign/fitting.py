"""Fit from purchased measurements. No survey or population input here."""

from dataclasses import dataclass
from time import perf_counter

import numpy as np

from . import banks, mixtures, moments, nets, probability, records, spectrum, training
from .layout import COUNTS
from .records import Fit
from .registry import CROSSED, STRENGTH, Arm

_COMPONENTS = (1, 2, 8, 8)


def _require_close(a, b, epsilon=1.0e-12):
    if (
        a.shape != b.shape
        or not np.isfinite(a).all()
        or not np.isfinite(b).all()
        or np.any(np.abs(a - b) > epsilon)
    ):
        raise ValueError("stored estimate disagrees with reconstruction")


@dataclass(frozen=True)
class Full:
    raw: banks.Bank
    table: banks.Bank
    common: np.ndarray
    spectral: spectrum.Aligned

    @classmethod
    def from_log(cls, data):
        raw = banks.full(data)
        table = banks.smooth(raw, STRENGTH)
        return cls(raw, table, banks.single(table.one), spectrum.fit(table.pair))

    def fields(self, paid, source):
        return (
            records.stamp(paid.job.header, paid.job.ids, paid.source(source)),
            self.raw.one,
            self.raw.pair,
            self.spectral.s,
        )

    def empirical(self, arm):
        if arm == Arm.UPDATE:
            return self.common
        if arm == Arm.BACKOFF_ONE:
            return banks.backoff(self.raw.one, False)
        if arm == Arm.BACKOFF_PAIR:
            return banks.backoff(self.raw.pair, True)
        if arm == Arm.PAIR:
            p = self.table.pair
            cells = p / p.sum(-1, keepdims=True)
            _require_close(cells, self.spectral.cells(20))
            return cells
        if Arm.INTERCEPT <= arm <= Arm.SVD9:
            return self.spectral.cells((0, 2, 7, 9)[arm - Arm.INTERCEPT])
        raise ValueError("no table estimator for this model")


class Batch:
    def __init__(self, paid):
        self.paid = paid
        self.ids = paid.job.ids
        self.sources = (1, CROSSED) if paid.job.n == 512 else (1,)
        self._tables = {}
        self._groups = {}
        self._starts = {}

    def base(self, source):
        if source not in self.sources:
            raise ValueError("no pair bank for selectively measured pieces")
        if source not in self._tables:
            self._tables[source] = Full.from_log(self.paid.source(source))
        return self._tables[source]

    def _hist(self, source):
        if source not in self._groups:
            rule = 1 if source == CROSSED else source
            self._groups[source] = banks.grouped(self.paid.source(source), rule)
        return self._groups[source]

    def prepare_classical(self):
        for source in self.sources:
            self.base(source)
        for source in range(1, 7 if CROSSED in self.sources else 6):
            self._hist(source)

    def net_inputs(self, source):
        if source not in self._starts:
            self._starts[source] = training.starts(self.base(source).table, self.ids)
        return self._starts[source]

    def save(self, folder):
        self.paid.save(folder / "0.npz")
        for source in self.sources:
            records.write(
                folder / f"{source}.npz", *self.base(source).fields(self.paid, source)
            )

    @classmethod
    def open(cls, folder, job):
        batch = cls(records.Paid.open(folder / "0.npz", job))
        stored = [records.stamp(job.header, job.ids, batch.paid.log, batch.paid.donors)]
        for source in batch.sources:
            observed = records.read(folder / f"{source}.npz", 4)
            expected = batch.base(source).fields(batch.paid, source)
            for x, y in zip(observed[:3], expected[:3], strict=True):
                records.same(x, y)
            _require_close(observed[-1], expected[-1])
            stored.append(records.stamp(*observed))
        batch.input_stamp = records.stamp(*stored)
        return batch

    def classical(self, m):
        a = m.arm
        if a < Arm.MIX1:
            return Fit.plain(self.base(m.source).empirical(a))
        if a <= Arm.GRID:
            hist = self._hist(m.source)
            if a == Arm.GRID:
                fit = mixtures.fit_grid(hist)
                w = fit.weights
            else:
                start = mixtures.starts(self.ids, _COMPONENTS[a - Arm.MIX1])
                fit = mixtures.fit(hist, start, binary=a == Arm.BINARY)
                w = fit.rows.reshape(len(hist), -1)
            return Fit.plain(fit.mass, w, np.column_stack([fit.initial, fit.final]))
        if a in (Arm.HIGH, Arm.SIGNED):
            measured = moments.measure(
                self.paid.source(m.source), m.source, a == Arm.SIGNED
            )
            return Fit.plain(
                measured.recover(STRENGTH),
                measured.numerator,
                measured.count.astype(float),
            )
        raise ValueError("expected a classical fit")

    def neural(self, m, device):
        from . import learn

        info, w, init = self.net_inputs(m.source).prepare(m.arch)
        steps, rate = m.opt
        snapshot = learn.train(info, m.arch, w, device, rate, (steps,))[0]
        check = training.replay(info, m.arch, snapshot.theta, snapshot.pred)
        cpu, engine = check.cpu, check.device
        metrics = np.column_stack(
            [
                engine.valid,
                cpu.valid,
                engine.loss,
                cpu.loss,
                engine.center,
                cpu.center,
                engine.white,
                cpu.white,
                check.error,
            ]
        )
        item = Fit(cpu.out, snapshot.theta, metrics, engine.out, check.valid)
        return item, (init, snapshot.seconds, check.reload_seconds)

    def _verify_mixture(self, m, row):
        a = m.arm
        size = len(row.out)
        if a == Arm.GRID:
            if np.any(row.theta <= 0) or np.any(abs(row.theta.sum(1) - 1) > 1.0e-11):
                raise ValueError("invalid fitted grid weights")
            mass = (
                row.theta[:, None] @ probability.features(mixtures.grid()[None])[0]
            )[:, 0]
            penalty = 16 * np.log(row.theta).mean(1)
        else:
            k = _COMPONENTS[a - Arm.MIX1]
            rows = row.theta.reshape(size, k, 2, 3)
            mass = probability.masses(rows, np.full((size, k), 1 / k))
            penalty = 0.1 * np.log(rows).sum((1, 2, 3))
        _require_close(row.out, mass)
        evidence = np.log(mass)
        if a == Arm.BINARY:
            # EM used a single high reply. The forecast divides its
            # conditional probability by two for the physical decoder.
            records.same(rows[:, :, :, 1], rows[:, :, :, 2])
            evidence += np.log(2) * COUNTS[:, [1, 2, 4, 5]].sum(1)
            penalty = (
                0.1 * np.log(rows[:, :, :, 0]) + 0.2 * np.log(2 * rows[:, :, :, 1])
            ).sum((1, 2))
        objective = (self._hist(m.source)[:, 1:] * evidence[:, 1:]).sum(1) + penalty
        initial, final = np.split(row.stats, 2, axis=1)
        if np.any(final < initial - 1.0e-8):
            raise ValueError("mixture trajectory lost objective")
        _require_close(objective, final.max(1), 1.0e-8)
        # A likelihood tie need not preserve cross-type coupling. Repeat
        # the registered starts and verify the actual selected parameters.
        fitted = self.classical(m)
        _require_close(row.stats, fitted.stats, 1.0e-8)
        _require_close(row.theta, fitted.theta, 1.0e-10)
        _require_close(row.out, fitted.out, 1.0e-10)
        return fitted.out

    @staticmethod
    def _device_loss(m, info, row):
        ok = row.stats[:, 0].astype(bool)
        stats = row.stats[ok, 2:]
        status = stats[:, [0, 2, 4]]
        if (
            not np.isfinite(status).all()
            or np.any(status < 0)
            or not np.isfinite(row.device[ok]).all()
        ):
            raise ValueError("invalid device diagnostics")
        if not m.arch.aligned and np.any(status[:, 1:] != 0):
            raise ValueError("nonzero code errors without an alignment objective")
        p = info.p[ok]
        r = p.sum(2, keepdims=True)
        out = row.device[ok]
        if m.arch != nets.Arch.DIRECT and np.any(np.abs(out.sum(-1) - 1) > 1.0e-10):
            raise ValueError("device output mass is not one")
        if m.arch.aligned:
            c = info.c[ok, None]
            norm = ((p - r * c) ** 2 / r / c).sum((1, 2))
            loss = m.arch.width - norm + (r * (p / r - out) ** 2 / c).sum((1, 2))
        elif m.arch == nets.Arch.DIRECT:
            loss = (r * (out - info.y[ok]) ** 2).sum((1, 2))
        else:
            q = out.reshape(p.shape)
            if np.any(q < 0):
                raise ValueError("negative categorical or single-receipt probability")
            # Only substitute the log at an underflowing cell. The same
            # weights must also predict underflow on independent reload.
            tiny = np.finfo(float).tiny
            mask = q < tiny
            logq = np.log(np.maximum(q, tiny))
            if mask.any():
                ref = nets.apply(
                    m.arch, row.theta[ok], info.c[ok]
                ).log_probability.reshape(p.shape)
                if np.any(ref[mask] > np.log(tiny) + 1.0e-8):
                    raise ValueError("unexplained probability underflow")
                logq[mask] = ref[mask]
            loss = -(p * logq).sum((1, 2))
        if not np.allclose(loss, stats[:, 0], rtol=1.0e-10, atol=1.0e-9):
            raise ValueError("device forecast contradicts its reported loss")

    def _verify_neural(self, m, row):
        info, w, _ = self.net_inputs(m.source).prepare(m.arch)
        cpu = nets.forecast(info, m.arch, row.theta)
        ok = row.valid
        if not np.array_equal(cpu.valid, row.stats[:, 1].astype(bool)):
            raise ValueError("lost CPU status")
        _require_close(cpu.out[cpu.valid], row.out[cpu.valid])
        for col, stat in [(3, cpu.loss), (5, cpu.center), (7, cpu.white)]:
            _require_close(stat[cpu.valid], row.stats[cpu.valid, col])
        self._device_loss(m, info, row)
        if m.arch.trainable < m.arch.size:
            compare = _require_close if m.arch == nets.Arch.SVD else records.same
            compare(row.theta[ok, m.arch.trainable :], w[ok, m.arch.trainable :])
        e = np.abs(row.out - row.device).reshape(len(ok), -1).max(1)
        if np.any(row.stats[ok, 8] < 0):
            raise ValueError("negative maximum output error")
        _require_close(row.stats[ok, 8], e[ok])
        if m.arch.aligned:
            best = self.base(m.source).spectral.optimum(m.arch.width).repeat(3)
            for i in (0, 1):
                keep = row.stats[:, i].astype(bool)
                if np.any(row.stats[keep, 2 + i] < best[keep] - 1.0e-10) or np.any(
                    row.stats[keep, 4 + i : 8 : 2] > 1.0e-10
                ):
                    raise ValueError("impossible alignment loss or code error")

        return cpu.out

    def verify(self, m, row):
        """Reconstruct without PyTorch, including the actual paid input."""
        row.validate(self.paid, m)
        if m.arm >= 30:
            return self._verify_neural(m, row)
        elif Arm.MIX1 <= m.arm <= Arm.GRID:
            return self._verify_mixture(m, row)
        else:
            again = self.classical(m)
            for x, y in [
                (row.theta, again.theta),
                (row.stats, again.stats),
                (row.out, again.out),
            ]:
                _require_close(x, y)
            return again.out


def nonneural(batch, m):
    """Report grouped count preparation once separately from individual fits."""
    t = perf_counter()
    row = batch.classical(m)
    return row, (0.0, perf_counter() - t, 0.0)
