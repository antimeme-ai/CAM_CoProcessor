"""Restore one controller on CPU using only one of its own paid acquisitions."""

import argparse
from dataclasses import dataclass
from operator import index
from pathlib import Path

import numpy as np

from . import (
    banks,
    fitting,
    issue,
    logs,
    mixtures,
    nets,
    offers,
    probability,
    records,
    registry,
)
from .layout import ACTIVE, LEFT, STATES, validate_policy
from .registry import FEES, STRENGTH, Arm

KEYS = (101, 151, 181, 221, 222, 223, 224, 225, 241, 242, 301, 351, 361, 371)
_VERSION = 1
_PRICES = np.array(FEES, np.uint8)


def _model(key):
    if key not in KEYS:
        raise ValueError("unavailable portable fit")
    return next(m for m in registry.fits(512) if m.key == key)


def _methods(m):
    return tuple(x for x in registry.methods(512) if x.model == m)


def _address(m, split, status):
    if split not in (0, 1) or status not in (0, 1) or (not status and m.arm < 30):
        raise ValueError("unsupported sample status")
    return np.array(
        [
            _VERSION,
            split,
            0,
            0,
            0,
            0,
            512,
            m.key,
            STRENGTH,
            m.setting if m.arm >= 30 else -1,
            status,
        ],
        np.int64,
    )


def _array(x, shape, dtype):
    if x.shape != shape or x.dtype != dtype or not np.isfinite(x).all():
        raise ValueError("wrong portable field")


@dataclass(frozen=True)
class Decision:
    code: np.ndarray
    price: offers.Surface | None


@dataclass(frozen=True)
class Controller:
    model: registry.Model
    methods: tuple
    valid: bool
    decisions: tuple

    def get(self, method, fee):
        m = index(method)
        i = [x.key for x in self.methods].index(m)
        j = FEES.index(index(fee))
        return self.decisions[j][i]


def _predict(m, x, common):
    raw = x[None]
    if m.arm >= 30:
        return issue.network(m.arch, raw, common, np.array([True]))
    if m.arm in (Arm.GRID, Arm.MIX8):
        return issue.Estimate(
            np.array([True]), probability.one(raw), probability.pair(raw)
        )
    if m.arm == Arm.UPDATE:
        return issue.single(raw)
    return issue.table(raw, common)


def _mixture(m, log, theta, ids):
    hist = banks.grouped(log, m.source)
    if m.arm == Arm.GRID:
        fit = mixtures.fit_grid(hist)
        w = fit.weights
        mass = theta[:, None] @ probability.features(mixtures.grid()[None])[0]
        if np.any(theta <= 0) or abs(float(theta.sum()) - 1) > 1.0e-11:
            raise ValueError("invalid grid weights")
        predicted = mass[:, 0]
    else:
        fit = mixtures.fit(hist, mixtures.starts(ids, 8))
        w = fit.rows.reshape(1, 48)
        predicted = probability.masses(
            theta.reshape(1, 8, 2, 3), np.full((1, 8), 1 / 8)
        )
    # A swapped cross-type pairing can have the same log likelihood.
    fitting._require_close(w, theta, 1.0e-10)
    fitting._require_close(fit.mass, predicted, 1.0e-10)
    return predicted[0], fit.mass[0]


@dataclass(frozen=True)
class File:
    header: np.ndarray
    root: np.ndarray
    log: np.ndarray
    theta: np.ndarray
    raw: np.ndarray
    fees: np.ndarray
    methods: np.ndarray
    code: np.ndarray

    @classmethod
    def select(cls, saved, ledger, key):
        """Export side only. Call on the first block verified under this ledger."""
        from . import sealed

        job = saved.paid.job
        if job != records.Job(ledger.panel, 512, 0):
            raise ValueError("use the first balanced acquisition at 512")
        m = _model(key)
        variants = _methods(m)
        cols = [sealed.where(512, x)[0] for x in variants]
        row = saved.fits[m]
        status = int(row.valid[0])
        code = saved.codes[0][:, cols].copy()
        return cls(
            _address(m, int(job.ids[0, 0]), status),
            ledger.root.copy(),
            saved.paid.source(m.source)[0].copy(),
            row.theta[0].copy() if status else np.empty(0),
            row.out[0].copy() if status else np.empty(0),
            _PRICES.copy(),
            np.array([x.key for x in variants], np.int64),
            code,
        )

    def fields(self):
        return (
            self.header,
            self.root,
            self.log,
            self.theta,
            self.raw,
            self.fees,
            self.methods,
            self.code,
        )

    def save(self, path):
        self.controller()
        return records.write(path, *self.fields()).tobytes().hex()

    @classmethod
    def open(cls, path, expected=None):
        fields = records.read(path, 8)
        if expected is not None and records.stamp(*fields).tobytes().hex() != expected:
            raise ValueError("different numerical package")
        return cls(*fields)

    def _check(self):
        _array(self.header, (11,), np.int64)
        _array(self.root, (32,), np.uint8)
        _array(self.log, (512, 4, 2), np.uint8)
        records.same(self.fees, _PRICES)
        m = _model(self.header[7])
        active = int(self.header[-1])
        records.same(self.header, _address(m, self.header[1], active))
        methods = _methods(m)
        records.same(self.methods, np.array([x.key for x in methods], np.int64))
        logs.validate(self.log, m.source, 13)
        _array(self.code, (2, len(methods), 285), np.uint8)
        validate_policy(self.code)
        raw, theta, _, _ = records.shapes(m)
        _array(self.theta, theta if active else (0,), np.float64)
        _array(self.raw, raw if active else (0,), np.float64)
        if not active and np.any(self.code):
            raise ValueError("failed fit missing direct fallback")
        return m, methods, bool(active)

    def _restore(self, m):
        log = self.log[None]
        full = fitting.Full.from_log(log) if m.source == 1 else None
        common = None if full is None else full.common
        if m.arm >= 30:
            info = nets.prepare(full.table, m.arch)
            check = nets.forecast(info, m.arch, self.theta[None])
            if not check.valid[0]:
                raise ValueError("unusable model")
            predictions = (check.out[0],)
        elif m.arm in (Arm.MIX8, Arm.GRID):
            predictions = _mixture(m, log, self.theta[None], self.header[None, 1:5])
        else:
            predictions = (full.empirical(m.arm)[0],)
        for j, q in enumerate(predictions):
            tol = 1.0e-10 if j == 1 else 1.0e-12
            fitting._require_close(self.raw, q, tol)
        return common, tuple(_predict(m, x, common) for x in (self.raw, *predictions))

    def controller(self):
        """Independent CPU calculations check the retained forecasts and every order."""
        m, methods, valid = self._check()
        if valid:
            common, predictors = self._restore(m)
        prices = []
        for i, fee in enumerate(FEES):
            group = []
            for j, method in enumerate(methods):
                code = self.code[i, j].copy()
                code.flags.writeable = False
                surface = None
                if valid:
                    surface = offers.price(predictors[0], common, fee, method.view)
                    records.same(code, surface.code)
                    for other in predictors[1:]:
                        surface.match(offers.price(other, common, fee, method.view))
                group.append(Decision(code, surface))
            prices.append(tuple(group))
        return Controller(m, methods, valid, tuple(prices))


def explain(decision, row):
    if row not in range(285) or not ACTIVE[row]:
        raise ValueError("choose a callable row with no outstanding commitment")
    h, a, b = STATES[row]
    print(f"row {row}  history {h}  pending {a} of type 2 and {b} of type 3")
    s = decision.price
    if s is None:
        print("failed model, direct treatment")
        return
    print("issued byte", int(s.code[row]), "at", s.fee / 2, "per point")
    print("settle all outstanding pieces  +0  (tie tolerance 1e-11)")
    for j in np.flatnonzero(s.available[row]):
        print(
            f"type {2 + j}  proposed byte {s.proposed[row, j]}  immediate {s.first[row, j]:+.12g}  total {s.total[row, j]:+.12g}"
        )
        if LEFT[row] == 2:
            for k, value in enumerate(s.branch[row, j]):
                take = s.proposed[row, j] & (4 << k)
                prob = s.receipt[row, j, k]
                label = "reconstructed" if s.signed else "predicted"
                print(
                    f"  grade {k + 1}  {label} mass {prob:.12g}  contribution {value:+.12g}  {'inspect' if take else 'treat'}"
                )


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("package", type=Path)
    parser.add_argument("method", type=int)
    parser.add_argument("fee", type=int, choices=FEES)
    parser.add_argument("--expected")
    parser.add_argument("--row", type=int, default=3)
    parser.add_argument("--write", type=Path)
    args = parser.parse_args()
    file = File.open(args.package, args.expected)
    decision = file.controller().get(args.method, args.fee)
    print("sample", records.stamp(*file.fields()).tobytes().hex())
    explain(decision, args.row)
    if args.write is not None:
        with args.write.open("xb") as f:
            f.write(decision.code.tobytes())


if __name__ == "__main__":
    main()
