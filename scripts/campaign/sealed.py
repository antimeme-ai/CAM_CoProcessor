"""Restore retained predictions and verify acquisition before scoring."""

from dataclasses import dataclass
from functools import lru_cache

import numpy as np

from . import bridge, logs, population, records, registry, release
from .records import Panel
from .registry import CROSSED, Arm, Model
from .streams import Purpose, stream


@lru_cache(maxsize=3)
def axis(n):
    return tuple(
        sorted((x.key, j) for x in registry.methods(n) for j in range(x.model.starts))
    )


@lru_cache(maxsize=360)
def where(n, method):
    return tuple(axis(n).index((method.key, j)) for j in range(method.model.starts))


@dataclass(frozen=True)
class Ledger:
    panel: Panel
    totals: np.ndarray
    digests: np.ndarray
    root: np.ndarray

    @classmethod
    def open(cls, root, panel, expected=None):
        jobs = records.jobs(panel)
        header, totals, digests = records.read(root / "0.npz", 3)
        records.same(header, np.stack([j.header for j in jobs]))
        checksum = records.stamp(header, totals, digests)
        if expected is not None and checksum.tobytes().hex() != expected:
            raise ValueError("unrecognized numerical release")
        if (
            totals.shape != (len(jobs), 5)
            or totals.dtype != np.int64
            or digests.shape != (len(jobs), 32)
            or digests.dtype != np.uint8
            or (root / "release.tsv").read_text(encoding="utf-8")
            != release.ledger_text(header, totals, digests)
        ):
            raise ValueError("unexpected ledger or missing releases")
        return cls(Panel(panel), totals, digests, checksum)


@dataclass(frozen=True)
class _Singles:
    common: np.ndarray


@dataclass(frozen=True)
class Saved:
    paid: records.Paid
    fits: dict
    packets: dict
    spectra: dict
    codes: np.ndarray
    valid: np.ndarray

    @property
    def sources(self):
        return tuple(self.spectra)

    def base(self, source):
        return _Singles(self.fits[Model(Arm.UPDATE, source)].out)

    def net_inputs(self, source):
        return _Singles(self.base(source).common.repeat(3, 0))

    @classmethod
    def open(cls, inputs, root, job, ledger):
        """Check numerical membership before opening any generating laws."""
        if ledger.panel != job.panel:
            raise ValueError("unexpected panel")
        k = records.jobs(job.panel).index(job)
        src, dst = job.folder(inputs), job.folder(root)
        paid = records.Paid.open(src / "0.npz", job)
        stamps = [records.stamp(job.header, job.ids, paid.log, paid.donors)]
        spectra = {}
        for source in (1, CROSSED) if job.n == 512 else (1,):
            fields = records.read(src / f"{source}.npz", 4)
            records.same(
                fields[0], records.stamp(job.header, job.ids, paid.source(source))
            )
            stamps.append(records.stamp(*fields))
            spectra[source] = fields[1:]
        signatures = [records.stamp(*stamps)]
        fits, packets = {}, {}
        totals = np.zeros(5, np.int64)
        for m in registry.fits(job.n):
            name = f"{m.key}.npz"
            row = records.Fit.open(src / name, paid, m)
            packet = release.Packet.open(dst / name, paid, m, row)
            signatures.append(records.stamp(*packet.fields(paid, m, row)))
            totals += [
                len(row.valid),
                (~row.valid).sum(),
                packet.actions.size // 285,
                packet.changed.sum(),
                packet.active.sum(),
            ]
            fits[m], packets[m] = row, packet
        records.same(ledger.totals[k], totals)
        records.same(ledger.digests[k], records.stamp(job.header, job.ids, *signatures))
        b = len(job.ids)
        codes = np.zeros((b, 2, len(axis(job.n)), 285), np.uint8)
        valid = np.ones((b, len(axis(job.n))), bool)
        saved = cls(paid, fits, packets, spectra, codes, valid)
        for m, row in fits.items():
            versions = registry.versions(m, job.n)
            packet = packets[m]
            records.same(packet.actions, release._compile(saved, m, row, versions))
            values = packet.actions.reshape(
                b, m.starts, 2, len(versions), 285
            ).swapaxes(1, 2)
            for i, method in enumerate(versions):
                cols = where(job.n, method)
                codes[:, :, cols, :] = values[:, :, :, i]
                valid[:, cols] = row.valid.reshape(b, m.starts)
        # Reference slots are reserved. Only the evaluator can fill them.
        return saved


def triggers(log):
    """Opening counts by rule, majority, full ordered triple and earned singleton.

    Use the private full collection to label the true underlying triple for
    accounting. No withheld grade is sent to a fit or decision.
    """
    west, north = log[0, ..., 0], log[0, ..., 1]
    result = np.zeros((len(west), 6, 2, 27, 4), np.int64)
    for k in (0, 1):
        a, b = 2 + k, 3 - k
        valid = ((west == a).sum(-1) == 3) & ((west == b).sum(-1) == 1)
        i, j = np.nonzero(valid)
        group = west[i, j]
        major = north[i, j][group == a].reshape(-1, 3)
        triple = (major.astype(int) - 1) @ np.array([9, 3, 1])
        extra = np.argmax(group == b, axis=1)
        for rule in range(6):
            grade = np.zeros_like(i) if rule == 0 else log[rule - 1, i, j, extra, 1]
            np.add.at(result, (i, rule, k, triple, grade), 1)
    return result


@dataclass(frozen=True)
class Observed:
    laws: np.ndarray
    totals: np.ndarray
    triples: np.ndarray


def observed(root, paid):
    """Replay the actual collection from profiles and match the issued inputs."""
    job = paid.job
    small = job.panel == Panel.SMALL
    shape = (2, 1, 1, 512) if small else (2, (12, 96)[job.panel], 3, 4096)

    def load(name, expected, directory="private"):
        a = np.load(root / directory / name, mmap_mode="r", allow_pickle=False)
        if a.shape != expected or a.dtype != np.uint8:
            raise ValueError("wrong shape or panel for acquisition replay")
        return a

    private = load("laws.npy", (*shape[:2], 8, 2, 3))
    profiles = job.extract(load("profiles.npy", (*shape, 4)))
    laws = np.empty((len(job.ids), 8, 2, 3), np.uint8)
    for k, (split, f, i, r) in enumerate(job.ids.tolist()):
        laws[k] = population.task(split, f, i)
        records.same(laws[k], private[f, i])
        sample = population.sample(
            laws[k], 4096, stream(Purpose.PIECES, split, f, i, r)
        )[: job.n]
        records.same(sample, profiles[k])
    totals = np.empty((len(job.ids), 6, 6), np.int64)
    for rule in logs.Rule:
        actual = job.extract(load(f"{int(rule)}.npy", (*shape, 6)))
        replay, audit = bridge.collect(profiles.reshape(-1, 4), rule)
        records.same(actual, audit.reshape(actual.shape))
        original = job.extract(load(f"{int(rule)}.npy", (*shape, 4, 2), "paid"))
        records.same(replay, original.reshape(-1, 4, 2))
        if rule != logs.Rule.DIRECT:
            records.same(replay, paid.source(rule).reshape(-1, 4, 2))
        totals[:, rule, 0] = bridge.bills(actual, 13).sum(1)
        totals[:, rule, 1:] = actual[:, :, :5].sum(1, dtype=np.int64)
    return Observed(laws, totals, triggers(paid.log))
