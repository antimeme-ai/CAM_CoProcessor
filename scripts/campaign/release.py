"""Compile, check and seal decisions before any population evaluation."""

import argparse
import multiprocessing
from concurrent.futures import ProcessPoolExecutor
from dataclasses import dataclass, replace
from itertools import repeat
from pathlib import Path
from time import perf_counter

import numpy as np

from . import fitting, issue, moments, plans, probability, records, registry
from .layout import ACTIVE, validate_policy
from .registry import FEES, Arm

_PRICE = np.asarray(FEES, np.uint8)


def _keys(m, n):
    return np.array([s.key for s in registry.versions(m, n)], np.int64)


@dataclass(frozen=True)
class Packet:
    actions: np.ndarray
    changed: np.ndarray
    active: np.ndarray
    seconds: float = 0.0

    def validate(self, paid, m, row):
        shape = (len(row.valid), 2, len(_keys(m, paid.job.n)))
        if self.actions.shape != (*shape, 285):
            raise ValueError("unregistered policy dimensions")
        validate_policy(self.actions)
        for t, limit in [(self.changed, 285), (self.active, int(ACTIVE.sum()))]:
            if (
                t.shape != shape
                or t.dtype != np.int64
                or np.any(t < 0)
                or np.any(t > limit)
                or np.any(t[~row.valid])
            ):
                raise ValueError("invalid reloaded action count")
        if (
            np.any(self.active > self.changed)
            or np.any(self.changed - self.active > 285 - ACTIVE.sum())
            or (m.arm < 30 and np.any(self.changed))
            or np.any(self.actions[~row.valid])
        ):
            raise ValueError("invalid action comparison or missing fallback")

    def fields(self, paid, m, row):
        return (
            row.digest(paid, m),
            _PRICE,
            _keys(m, paid.job.n),
            self.actions,
            self.changed,
            self.active,
        )

    def save(self, path, paid, m, row):
        self.validate(paid, m, row)
        return records.write(path, *self.fields(paid, m, row))

    @classmethod
    def open(cls, path, paid, m, row):
        tag, fees, keys, *values = records.read(path, 6)
        records.same(tag, row.digest(paid, m))
        records.same(fees, _PRICE)
        records.same(keys, _keys(m, paid.job.n))
        item = cls(*values)
        item.validate(paid, m, row)
        return item


def estimate(batch, m, row, device=False):
    """Restore conditional forecasts. Moment fits retain unnormalized gains."""
    a = m.arm
    if a >= 30:
        common = batch.net_inputs(m.source).common
        q = row.device if device else row.out
        return issue.network(m.arch, q, common, row.valid), common
    if a >= Arm.SIGNED:
        raise ValueError("price these returns without normalizing")
    if a >= Arm.MIX1:
        # Selective mixtures are complete policies. They have no full
        # empirical bank and must never receive full-log marginals.
        common = batch.base(m.source).common if m.source in batch.sources else None
        return issue.Estimate(
            row.valid, probability.one(row.out), probability.pair(row.out)
        ), common
    common = batch.base(m.source).common
    if a <= Arm.BACKOFF_ONE:
        return issue.single(row.out), common
    return issue.table(row.out, common), common


def _compile(batch, m, row, versions, device=False):
    if m.arm in (Arm.HIGH, Arm.SIGNED):
        return np.stack(
            [moments.decide(row.out, f, m.arm == Arm.SIGNED).code for f in FEES], axis=1
        )[:, :, None]
    model, common = estimate(batch, m, row, device)

    def one(spec, fee):
        if spec.model.arm in (Arm.GREEDY, Arm.ONE):
            look = plans.Look.GREEDY if spec.model.arm == Arm.GREEDY else plans.Look.ONE
            return plans.solve(model.own, fee, mode=look).code
        return model.code(common, fee, spec.view)

    return np.stack(
        [np.stack([one(x, fee) for x in versions], axis=1) for fee in FEES], axis=1
    )


def build(batch, m, row):
    reconstructed = batch.verify(m, row)
    n = batch.paid.job.n
    versions = registry.versions(m, n)
    start = perf_counter()
    code = _compile(batch, m, row, versions)
    elapsed = perf_counter() - start
    # Forecast tolerance never permits a different paid decision.
    if not np.array_equal(reconstructed[row.valid], row.out[row.valid]):
        records.same(
            code, _compile(batch, m, replace(row, out=reconstructed), versions)
        )
    if m.arm == Arm.PAIR:
        full = records.Fit.plain(batch.base(m.source).spectral.cells(20))
        records.same(code, _compile(batch, m, full, versions))
    if m.arm >= 30:
        compare = _compile(batch, m, row, versions, device=True)
        for i, x in enumerate(versions):
            for j, y in enumerate(versions[:i]):
                if x.view == y.view:
                    records.same(code[:, :, i], code[:, :, j])
        diff = compare != code
        changed = diff.sum(-1, dtype=np.int64)
        active = diff[..., ACTIVE].sum(-1, dtype=np.int64)
    else:
        changed = active = np.zeros(code.shape[:-1], dtype=np.int64)
    packet = Packet(code, changed, active, elapsed)
    packet.validate(batch.paid, m, row)
    return packet


@dataclass(frozen=True)
class Seal:
    digest: np.ndarray
    fits: int
    failures: int
    policies: int
    changed: int
    active: int


def block(job, inputs, root, verify=False):
    src = job.folder(inputs)
    dst = job.folder(root)
    batch = fitting.Batch.open(src, job)
    paid = batch.paid
    packages = []
    for m in registry.fits(job.n):
        name = f"{m.key}.npz"
        row = records.Fit.open(src / name, paid, m)
        packet = build(batch, m, row)
        if verify:
            stored = Packet.open(dst / name, paid, m, row)
            for x, y in zip(
                stored.fields(paid, m, row), packet.fields(paid, m, row), strict=True
            ):
                records.same(x, y)
        packages.append((m, row, packet))
    digests = []
    if not verify:
        dst.mkdir(parents=True, exist_ok=False)
    for m, row, packet in packages:
        if verify:
            digest = records.stamp(*packet.fields(paid, m, row))
        else:
            digest = packet.save(dst / f"{m.key}.npz", paid, m, row)
        digests.append(digest)
    if not verify:
        with (dst / "2.tsv").open("x", encoding="utf-8") as file:
            print("fit", "count", "methods", "prices", "compile_s", sep="\t", file=file)
            for m, row, p in packages:
                print(
                    m.key,
                    len(row.valid),
                    p.actions.shape[2],
                    len(FEES),
                    p.seconds,
                    sep="\t",
                    file=file,
                )
    return Seal(
        records.stamp(job.header, job.ids, batch.input_stamp, *digests),
        sum(len(x.valid) for _, x, _ in packages),
        sum(int((~x.valid).sum()) for _, x, _ in packages),
        sum(x.actions.size // 285 for _, _, x in packages),
        sum(int(x.changed.sum()) for _, _, x in packages),
        sum(int(x.active.sum()) for _, _, x in packages),
    )


def ledger_text(header, totals, stamps):
    ledger = "panel\tbudget\tblock\tfits\tfailures\tpolicies\tchanged\tactive\tsha256\n"
    for h, t, d in zip(header, totals, stamps, strict=True):
        ledger += "\t".join(str(v) for v in [*h, *t, d.tobytes().hex()]) + "\n"
    return ledger


def run(inputs, root, panel, workers, verify):
    jobs = records.jobs(panel)
    if workers < 1:
        raise ValueError("positive worker count required")
    if not verify:
        root.mkdir(parents=True, exist_ok=False)
    args = jobs, repeat(inputs), repeat(root), repeat(verify)
    if workers == 1:
        result = list(map(block, *args))
    else:
        with ProcessPoolExecutor(
            max_workers=workers, mp_context=multiprocessing.get_context("spawn")
        ) as pool:
            result = list(pool.map(block, *args))
    header = np.stack([j.header for j in jobs])
    totals = np.array(
        [[x.fits, x.failures, x.policies, x.changed, x.active] for x in result],
        np.int64,
    )
    stamps = np.stack([x.digest for x in result])
    fields = header, totals, stamps
    ledger = ledger_text(*fields)
    if verify:
        for x, y in zip(fields, records.read(root / "0.npz", 3), strict=True):
            records.same(x, y)
        if (root / "release.tsv").read_text(encoding="utf-8") != ledger:
            raise ValueError("published block ledger disagrees with numerical checks")
    else:
        records.write(root / "0.npz", *fields)
        (root / "release.tsv").write_text(ledger, encoding="utf-8")
    print("fits, failures, policies, changed and active", *totals.sum(0))
    print("numerical release", records.stamp(*fields).tobytes().hex())
    return fields


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("inputs", type=Path)
    parser.add_argument("root", type=Path)
    parser.add_argument("--panel", type=int, choices=(0, 1, 2), required=True)
    parser.add_argument("--workers", type=int, default=1)
    parser.add_argument("--verify", action="store_true")
    args = parser.parse_args()
    run(args.inputs, args.root, args.panel, args.workers, args.verify)


if __name__ == "__main__":
    main()
