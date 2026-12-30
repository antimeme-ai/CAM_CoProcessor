"""Evaluate a complete numerical release. Requires only NumPy and cam-campaign."""

import argparse
import multiprocessing
from concurrent.futures import ProcessPoolExecutor
from dataclasses import dataclass, fields
from itertools import repeat
from pathlib import Path
from time import perf_counter

import numpy as np

from . import common, diagnostics, records, scores, sealed
from .registry import FEES
from .scores import DEN
from .scores import Metric as M


def _header(job, ledger):
    if ledger.panel != job.panel:
        raise ValueError("unexpected panel")
    return (
        job.header,
        job.ids,
        ledger.root,
        np.array(FEES, np.uint8),
        np.array(sealed.axis(job.n), np.int64),
    )


def _required(x, shape, dtype):
    if x.shape != shape or x.dtype != dtype:
        raise ValueError("incorrect score dimensions or type")


def _outcomes(val, draw):
    """Identities independent of compilation, including otherwise unused fields."""

    def different(a, b):
        return np.any(np.abs(a - b) > 1.0e-11)

    def v(key):
        return val[..., key]

    price = np.asarray(FEES)[None, :, None] / 2
    bought = val[..., M.BUY1 : M.NEGATIVE1]
    flows = val[..., M.REACH1 : M.BUY1]
    bad = val[..., M.NEGATIVE1 : M.LAST]
    left = np.broadcast_to([0.0256, 0.1536, 0.4096, 0.4096], flows.shape).copy()
    left[..., 1:3] += bought[..., 2:4]
    expected = 56 * v(M.DECLARATIONS) - 12 * v(M.STROKES) - price * v(M.POINTS)
    if (
        different(v(M.NET), expected)
        or different(v(M.POINTS), 4 + bought.sum(-1) + v(M.LAST))
        or different(flows, left)
        or np.any(val[..., 1 : M.IMMEDIATE_ERROR] < 0)
        or np.any(bad > bought)
        or np.any(bought > flows)
        or np.any(v(M.LAST) > v(M.BUY2))
        or np.any(v(M.INVEST) > v(M.NEGATIVE2))
        or np.any(v(M.SAVE) > 5.5 * v(M.INVEST) + 1.0e-11)
        or np.any(v(M.FORCED_SAVE) > 5.5 * v(M.FORCED_INVEST) + 1.0e-11)
        or (
            draw
            and np.any(val[..., [M.INVEST, M.SAVE, M.FORCED_INVEST, M.FORCED_SAVE]])
        )
        or np.any(val[..., M.WRONG_FIRST : M.FORCED_SAVE] > 0.9728 + 1.0e-11)
        or np.any(v(M.WRONG_REPLY) + v(M.STOP) > 0.9728 + 1.0e-11)
        or np.any(v(M.FORCED_INVEST) + v(M.STOP) > 0.9728 + 1.0e-11)
        or different(v(M.STOP)[:, :, 0], 0.9728)
        or np.any(v(M.REPLY)[:, :, 0])
        or np.any(v(M.STOP)[:, :, 2])
    ):
        raise ValueError("inconsistent decision rates, purchases or charges")

    # Always buying both, versus neither, earns the two unconditional
    # gains on the forced pair. In ordinary work there are 3.2 highs.
    lost = v(M.FIRST) + v(M.REPLY)
    net = v(M.NET)
    if different(
        lost[:, :, 0] - lost[:, :, 2], 0.9728 * (net[:, :, 2] - net[:, :, 0]) / 1.6
    ):
        raise ValueError("forced and naturally reached comparisons disagree")


@dataclass(frozen=True)
class Sheet:
    valid: np.ndarray
    totals: np.ndarray
    triples: np.ndarray
    spectra: np.ndarray
    events: np.ndarray
    detail: np.ndarray
    unique: np.ndarray
    half: np.ndarray
    value: np.ndarray
    change: np.ndarray
    reprice: np.ndarray

    def validate(self, job):
        b, c = len(job.ids), len(sealed.axis(job.n))
        tasks = 1 if job.panel == records.Panel.SMALL else 12
        sizes = (b, 2, 2, c)
        _required(self.valid, (b, c), np.bool_)
        _required(self.totals, (b, 6, 6), np.int64)
        _required(self.triples, (b, 6, 2, 27, 4), np.int64)
        _required(self.spectra, (b, 2 if job.n == 512 else 1, 4, 22), np.float64)
        _required(self.events, (b, len(diagnostics.PRODUCTS), 70, 5), np.float64)
        _required(self.detail, (b, c, len(diagnostics.Detail)), np.float64)
        _required(self.unique, (tasks, 2), np.int64)
        _required(self.half, sizes, np.int64)
        _required(self.value, (*sizes, len(M)), np.float64)
        _required(self.change, (*sizes, 6), np.float64)
        _required(self.reprice, (b, 2, c, 6), np.float64)
        t = self.totals
        if (
            np.any(t[:, :, 0] != 112 * t[:, :, 3] - 24 * t[:, :, 1] - 13 * t[:, :, 2])
            or np.any(t[:, :, 3] != t[:, :, 4])
            or np.any(t[:, :, 3] != t[:, 0:1, 3])
            or np.any(t[:, 0, 2] != 4 * job.n)
            or np.any(t[:, 1, 2] != 4 * job.n + t[:, 1, 3])
            or np.any(t[:, 0, 1] != 4 * job.n + t[:, 0, 3])
        ):
            raise ValueError("incorrect training bills")
        use = scores.paired(job.n) >= 0
        if (
            not self.valid[:, :9].all()
            or np.any(self.unique < 1)
            or np.any(self.unique > c * b // tasks)
            or not np.isfinite(self.value[..., : M.IMMEDIATE_ERROR]).all()
            or not np.isfinite(self.reprice).all()
            or not np.isfinite(self.events).all()
            or not np.isfinite(self.change[:, :, :, use]).all()
            or not np.isnan(self.change[:, :, :, ~use]).all()
            or np.isinf(self.value).any()
            or np.isinf(self.detail).any()
        ):
            raise ValueError("incomplete evaluation or invalid counts")
        fixed = self.value[:, :, :, :3:2, M.REMOVED]
        if np.any(fixed != fixed[:, 0:1, 0:1, :]):
            raise ValueError(
                "direct or full expected removal changed across prices or distributions"
            )
        for draw, den in enumerate(DEN):
            cash = self.half[:, :, draw]
            val = self.value[:, :, draw]
            _outcomes(val, draw)
            net = val[:, :, :, M.NET]
            best = (4, 8)[draw]
            if (
                np.any(cash > cash[:, :, best, None])
                or not np.array_equal(cash / (2 * den), net)
                or np.any(cash[:, :, 0] != np.array([668, 648]) * (den // 5))
                or not np.allclose(
                    net + val[:, :, :, M.LOSS1 : M.LATCH + 1].sum(-1),
                    net[:, :, best, None],
                    rtol=0.0,
                    atol=1.0e-11,
                )
                or np.any(val[:, :, :, M.PASSES] != 3.2)
                or np.any(val[:, :, :, M.DECLARATIONS] != 3.2)
            ):
                raise ValueError("inconsistent deployed outcomes")
            if np.any((cash != cash[:, :, 0:1]) & ~self.valid[:, None]):
                raise ValueError("incorrect fallback for a failed fit")

    def arrays(self, job, ledger):
        self.validate(job)
        return (*_header(job, ledger), *(getattr(self, x.name) for x in fields(self)))

    def save(self, root, job, ledger):
        data = self.arrays(job, ledger)
        folder = job.folder(root)
        folder.mkdir(parents=True, exist_ok=False)
        return records.write(folder / "0.npz", *data)

    @classmethod
    def open(cls, root, job, ledger, tag):
        header = _header(job, ledger)
        data = records.read(job.folder(root) / "0.npz", len(header) + len(fields(cls)))
        records.same(tag, records.stamp(*data))
        for x, y in zip(header, data[: len(header)], strict=True):
            records.same(x, y)
        sheet = cls(*data[len(header) :])
        sheet.validate(job)
        return sheet


def block(job, work, inputs, issued, ledger):
    saved = sealed.Saved.open(inputs, issued, job, ledger)
    env = sealed.observed(work, saved.paid)
    diag = diagnostics.measure(saved, env.laws)
    b, c = saved.valid.shape
    m = 1 if job.panel == records.Panel.SMALL else 3
    shape = (b, 2, 2, c)
    unique = np.empty((b // m, 2), np.int64)
    half = np.empty(shape, np.int64)
    value = np.empty((*shape, len(M)))
    change = np.empty((*shape, 6))
    reprice = np.empty((b, 2, c, 6))
    for k, i in enumerate(range(0, b, m)):
        r = slice(i, i + m)
        law = env.laws[i]
        if np.any(env.laws[r] != law) or np.any(job.ids[r, :3] != job.ids[i, :3]):
            raise ValueError("mismatched task in a repetition block")
        policies = []
        for j, fee in enumerate(FEES):
            x = scores.play(saved.codes[r, j], law, fee, job.n)
            unique[k, j] = x.unique
            half[r, j] = x.half
            value[r, j] = x.value
            change[r, j] = x.change
            policies.append(x.code.reshape(-1, 285))
            for draw in range(2):
                forced = common.forced(law, fee, bool(draw))
                diag.errors(value[r, j, draw], r, forced)
                if j == 1:
                    delta = forced.changed(*policies)
                    reprice[r, draw] = np.column_stack(delta).reshape(m, c, 6)
    sheet = Sheet(
        saved.valid,
        env.totals,
        env.triples,
        diag.spectra,
        diag.events,
        diag.detail,
        unique,
        half,
        value,
        change,
        reprice,
    )
    sheet.validate(job)
    return sheet


def _deliver(job, work, inputs, issued, ledger, root, verify):
    start = perf_counter()
    x = block(job, work, inputs, issued, ledger)
    if verify:
        tag = records.stamp(*x.arrays(job, ledger))
        Sheet.open(root, job, ledger, tag)
    else:
        tag = x.save(root, job, ledger)
    print(
        f"n={job.n} block={job.index} unique={x.unique.sum()} seconds={perf_counter() - start:.3f}",
        flush=True,
    )
    return tag


def _index(ledger):
    return ledger.root, np.stack([job.header for job in records.jobs(ledger.panel)])


def validated(root, ledger):
    release, headers, tags = records.read(root / "0.npz", 3)
    records.same(release, ledger.root)
    records.same(headers, _index(ledger)[1])
    jobs = records.jobs(ledger.panel)
    _required(tags, (len(jobs), 32), np.uint8)
    return {j: Sheet.open(root, j, ledger, t) for j, t in zip(jobs, tags, strict=True)}


def run(work, inputs, issued, root, panel, workers, expected, verify=False):
    if not expected or workers < 1:
        raise ValueError(
            "supply the expected release checksum and a positive worker count"
        )
    ledger = sealed.Ledger.open(issued, panel, expected)
    jobs = records.jobs(panel)
    if not verify:
        root.mkdir(exist_ok=False, parents=True)
    args = (
        jobs,
        repeat(work),
        repeat(inputs),
        repeat(issued),
        repeat(ledger),
        repeat(root),
        repeat(verify),
    )
    if workers == 1:
        tags = np.stack(list(map(_deliver, *args)))
    else:
        with ProcessPoolExecutor(
            max_workers=workers, mp_context=multiprocessing.get_context("spawn")
        ) as pool:
            tags = np.stack(list(pool.map(_deliver, *args)))
    index = (*_index(ledger), tags)
    if verify:
        for x, y in zip(index, records.read(root / "0.npz", 3), strict=True):
            records.same(x, y)
    else:
        records.write(root / "0.npz", *index)
    digest = records.stamp(*index).tobytes().hex()
    print("issued", expected)
    print("scored", digest)
    return digest


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("work", type=Path)
    parser.add_argument("inputs", type=Path)
    parser.add_argument("issued", type=Path)
    parser.add_argument("root", type=Path)
    parser.add_argument("--panel", type=int, choices=(0, 1, 2), required=True)
    parser.add_argument("--workers", type=int, default=1)
    parser.add_argument("--expected", required=True)
    parser.add_argument("--verify", action="store_true")
    args = parser.parse_args()
    run(**vars(args))


if __name__ == "__main__":
    main()
