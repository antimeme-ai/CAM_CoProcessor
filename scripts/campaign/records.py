"""Fixed numerical records for fitting and delivering paid campaign models."""

from dataclasses import dataclass
from enum import IntEnum
from hashlib import sha256

import numpy as np

from . import crossing, logs, registry
from .registry import CROSSED, Arm


class Panel(IntEnum):
    DEVELOPMENT = 0
    COMPARISON = 1
    SMALL = 2


@dataclass(frozen=True)
class Job:
    panel: Panel
    n: int
    index: int

    def __post_init__(self):
        object.__setattr__(self, "panel", Panel(self.panel))
        if (
            self.n not in registry.BUDGETS
            or self.index not in range(2 * self.blocks)
            or (self.panel == Panel.SMALL and self.n != 512)
        ):
            raise ValueError("unregistered acquisition block")

    @property
    def blocks(self):
        return 8 if self.panel == Panel.COMPARISON else 1

    @property
    def ids(self):
        f, k = divmod(self.index, self.blocks)
        if self.panel == Panel.SMALL:
            return np.array([[0, f, 0, 0]], np.int64)
        return np.array(
            [[int(self.panel), f, 12 * k + i, j] for i, j in np.ndindex(12, 3)],
            np.int64,
        )

    @property
    def header(self):
        return np.array([int(self.panel), self.n, self.index], np.int64)

    def folder(self, root):
        return root / str(self.n) / str(self.index)

    def extract(self, source):
        # Slice the nested prefix of each log without flattening piece IDs.
        _, f, i, j = self.ids.T
        return source[f, i, j, : self.n]


def jobs(panel):
    panel = Panel(panel)
    sizes = (512,) if panel == Panel.SMALL else registry.BUDGETS
    blocks = Job(panel, 512, 0).blocks
    return tuple(Job(panel, n, i) for n in sizes for i in range(2 * blocks))


def stamp(*arrays):
    """Include dtype and shape. This checks record integrity and provenance."""
    h = sha256()
    for a in arrays:
        if not isinstance(a, np.ndarray) or a.dtype.kind not in "biuf":
            raise ValueError("only numeric arrays are accepted")
        h.update(a.dtype.str.encode("ascii") + b"\0")
        h.update(np.asarray((a.ndim, *a.shape), dtype="<u8").tobytes())
        h.update(a.tobytes(order="C"))
    return np.frombuffer(h.digest(), np.uint8)


def write(path, *arrays):
    digest = stamp(*arrays)
    with path.open("xb") as file:
        np.savez(file, *arrays, digest)
    return digest


def read(path, count):
    with np.load(path, allow_pickle=False) as archive:
        if archive.files != [f"arr_{i}" for i in range(count + 1)]:
            raise ValueError("unexpected record fields")
        *arrays, digest = (archive[key] for key in archive.files)
    if digest.dtype != np.uint8 or not np.array_equal(stamp(*arrays), digest):
        raise ValueError("record does not match stored digest")
    return tuple(arrays)


def same(a, b):
    if a.dtype != b.dtype or not np.array_equal(a, b):
        raise ValueError("record belongs to another task, fit, input or price")


@dataclass(frozen=True)
class Paid:
    job: Job
    log: np.ndarray
    donors: np.ndarray

    @property
    def full(self):
        return self.log[0]

    def source(self, source):
        if source == CROSSED and self.job.n == 512:
            return self.full.reshape(len(self.full), -1, 2)[
                np.arange(len(self.full))[:, None, None], self.donors
            ]
        if source not in range(1, 6):
            raise ValueError("no paid array for this model")
        return self.log[source - 1]

    def _check(self):
        if (
            self.log.shape != (5, len(self.job.ids), self.job.n, 4, 2)
            or self.log.dtype != np.uint8
        ):
            raise ValueError("incomplete acquisition record")
        for rule, row in enumerate(self.log, 1):
            logs.validate(row, rule)
            if not np.array_equal(row[..., 0], self.full[..., 0]) or np.any(
                (row[..., 1] != 0) & (row[..., 1] != self.full[..., 1])
            ):
                raise ValueError("the paid observations disagree on common pieces")

    def validate(self):
        self._check()
        length = 512 if self.job.n == 512 else 0
        if (
            self.donors.shape != (len(self.full), length, 4)
            or self.donors.dtype != np.int64
        ):
            raise ValueError("wrong number of donor positions")
        if length:
            for log, ids in zip(self.full, self.donors, strict=True):
                crossing.check(log[:, :, 0], ids)

    @classmethod
    def create(cls, job, data):
        empty = np.empty((len(job.ids), 0, 4), np.int64)
        new = cls(job, np.ascontiguousarray(data), empty)
        new._check()
        if job.n == 512:
            _, ids = crossing.full(new.full, job.ids)
            new = cls(job, new.log, ids.astype(np.int64))
        return new

    def save(self, path):
        self.validate()
        return write(path, self.job.header, self.job.ids, self.log, self.donors)

    @classmethod
    def open(cls, path, job):
        header, ids, log, donors = read(path, 4)
        same(header, job.header)
        same(ids, job.ids)
        x = cls(job, log, donors)
        x.validate()
        if job.n == 512:
            _, expected = crossing.full(x.full, job.ids)
            same(donors, expected.astype(np.int64))
        return x

    def inputs(self, m):
        """Numerical header binds the fit to only its own earned data."""
        key = np.array(
            [m.key, m.starts, registry.STRENGTH, m.setting if m.arm >= 30 else -1],
            np.int64,
        )
        return stamp(self.job.header, self.job.ids, key, self.source(m.source))


def shapes(m):
    """Trailing dimensions of output, parameter, diagnostic and device arrays."""
    a = m.arm
    if a >= 30:
        out = (84, 2, 3) if a == Arm.SINGLE else (28, 9 if a == Arm.RETURNS else 21)
        return out, (m.arch.size,), (9,), out
    if a in (Arm.HIGH, Arm.SIGNED):
        return (70,), (70,), (70,), (0,)
    if Arm.MIX1 <= a <= Arm.GRID:
        k = (1, 2, 8, 8, 1024)[a - Arm.MIX1]
        return (
            (210,),
            (1024 if a == Arm.GRID else 6 * k,),
            (2 if a == Arm.GRID else 8,),
            (0,),
        )
    if Arm.UPDATE <= a <= Arm.SVD9:
        return ((84, 2, 3) if a <= Arm.BACKOFF_ONE else (28, 21)), (0,), (0,), (0,)
    raise ValueError("unfitted comparator")


@dataclass(frozen=True)
class Fit:
    out: np.ndarray
    theta: np.ndarray
    stats: np.ndarray
    device: np.ndarray
    valid: np.ndarray

    @classmethod
    def plain(cls, out, theta=None, stats=None):
        n = len(out)
        empty = np.empty((n, 0))
        return cls(
            out,
            empty if theta is None else theta,
            empty if stats is None else stats,
            empty,
            np.ones(n, bool),
        )

    def validate(self, paid, m):
        if m not in registry.fits(paid.job.n):
            raise ValueError("not a fitted model for this log")
        n = len(paid.job.ids) * m.starts
        if self.valid.dtype != np.bool_ or self.valid.shape != (n,):
            raise ValueError("wrong number of model statuses")
        for x, s in zip(
            (self.out, self.theta, self.stats, self.device), shapes(m), strict=True
        ):
            if (
                x.dtype != np.float64
                or x.shape != (n, *s)
                or not np.isfinite(x[self.valid]).all()
            ):
                raise ValueError("malformed or nonfinite fit")
        if m.arm < 30:
            if not self.valid.all():
                raise ValueError("missing classical fit")
        else:
            flags = self.stats[:, :2]
            if not np.all((flags == 1) | (flags == 0)) or not np.array_equal(
                flags.all(1), self.valid
            ):
                raise ValueError("training or reload status lost")

    def digest(self, paid, m):
        return stamp(
            paid.inputs(m), self.out, self.theta, self.stats, self.device, self.valid
        )

    def save(self, path, paid, m):
        self.validate(paid, m)
        return write(
            path,
            paid.inputs(m),
            self.out,
            self.theta,
            self.stats,
            self.device,
            self.valid,
        )

    @classmethod
    def open(cls, path, paid, m):
        tag, *values = read(path, 6)
        same(tag, paid.inputs(m))
        item = cls(*values)
        item.validate(paid, m)
        return item
