"""Prepare numerical fitting material from the public direct calibration transcript."""

import argparse
from dataclasses import dataclass, fields
from pathlib import Path
from time import perf_counter

import numpy as np

from scripts.advance.data import SIZE, require, same

from . import calibration
from .contact import _bits, _first, calibrated
from .grids import compile_grid, make
from .search import full, menu
from .value import BASE, inputs, key, matrix_scores, normalized, weights


def tsv(path, header, rows):
    with path.open("x", encoding="ascii") as output:
        print(*header.split(), sep="\t", file=output)
        for row in rows:
            print(
                *(
                    int(x) if isinstance(x, (int, np.integer, bool, np.bool_)) else x
                    for x in row
                ),
                sep="\t",
                file=output,
            )


def archive(path, *arrays):
    with path.open("xb") as file:
        np.savez(file, *arrays)


def arrays(path):
    with np.load(path, allow_pickle=False) as f:
        require(f.files == [f"arr_{i}" for i in range(len(f.files))], "array order")
        return tuple(f[name] for name in f)


class Stored:
    def save(self, path):
        archive(path, *(getattr(self, f.name) for f in fields(self)))

    @classmethod
    def load(cls, path):
        return cls(*arrays(path))


def matrices(bits):
    """Reuse a computation only for equal binary geometry, without any metadata."""
    distinct, back = np.unique(bits, axis=0, return_inverse=True)
    return distinct, back.ravel().astype(np.int32)


@dataclass(frozen=True)
class Marks(Stored):
    bits: np.ndarray
    t: np.ndarray
    u: np.ndarray

    def __post_init__(self):
        _bits(self.bits)
        _first(self.bits, self.t)
        require(
            self.u.dtype == np.uint8
            and self.u.shape == (len(self.bits), 8, 112, 112, 4)
            and self.u.max() <= 16,
            "terminal records",
        )


@dataclass(frozen=True)
class Samples(Stored):
    """The model-facing table has neither generator labels nor old trial rows."""

    bits: np.ndarray
    index: np.ndarray
    x: np.ndarray
    geometry: np.ndarray
    weights: np.ndarray
    restricted: np.ndarray
    full: np.ndarray

    def __post_init__(self):
        _bits(self.bits)
        n = len(self.x)
        require(
            n > 0
            and self.index.shape == (n,)
            and self.index.dtype.kind in "iu"
            and self.index.min() >= 0
            and self.index.max() < len(self.bits)
            and len(np.unique(self.index)) == len(self.bits)
            and np.array_equal(np.unique(self.bits, axis=0), self.bits),
            "geometry index",
        )
        require(
            self.x.shape == (n, 254)
            and self.x.dtype == np.float32
            and np.all((0 <= self.x) & (self.x <= 1))
            and np.array_equal(self.x * 16, np.rint(self.x * 16)),
            "decision inputs",
        )
        same(
            self.x[:, :238],
            self.bits[self.index].reshape(n, 238),
            "inconsistent decision geometry",
        )
        require(
            self.geometry.shape == (n, 99)
            and self.geometry.dtype == np.int16
            and self.geometry.min() >= 0
            and self.geometry[:, -1].max() <= 1
            and np.all(self.x[:, -2] > self.x[:, -1])
            and self.x[:, -1].min() > 0
            and self.weights.shape == (n,)
            and self.weights.dtype == np.int64
            and np.all(self.weights > 0),
            "geometric references and weights",
        )
        for d in (self.restricted, self.full):
            require(
                d.shape == (n, 21) and d.dtype == np.uint8 and np.all(d <= SIZE),
                "counts",
            )
        require(np.all(self.restricted <= self.full), "restricted exceeds full menu")

    @property
    def caps(self):
        return (self.x[:, 238:252] * 16).astype(np.uint8).reshape(-1, 2, 7)

    @property
    def needs(self):
        return (self.x[:, 252:] * 16).astype(np.uint8)

    def direct(self, strong, head):
        require(head in (1, 2, 3), "decision head")
        d = self.full if strong else self.restricted
        if head == 1:
            return (d / SIZE).astype(np.float32)
        return normalized(matrix_scores(d), self.weights)


@dataclass(frozen=True)
class Construction:
    geometry: float
    marks: float
    restricted: float
    full: float
    effort: np.ndarray


def build(batch, response, threads):
    start = perf_counter()
    c = compile_grid(batch.grid)
    bits, index = matrices(c.bits)
    x = inputs(c)
    geo = key(c, 2)
    w = weights(batch)
    a = perf_counter()
    marks = Marks(bits, *calibrated(bits, response))
    b = perf_counter()
    d = menu(marks.t, marks.u, c.caps, c.needs, index, threads=threads)
    e = perf_counter()
    f = full(c.reduced, response, threads=threads)
    end = perf_counter()
    require(np.all(f.count <= SIZE), "invalid full count before conversion")
    samples = Samples(bits, index, x, geo, w, d.count.copy(), f.count.astype(np.uint8))
    return (
        samples,
        marks,
        Construction(a - start, b - a, e - b, end - e, f.effort.sum(axis=0)),
    )


def prepare(root, threads=1, calibrations=BASE / "marks/calibration"):
    """Build only fitting and tuning samples. No observer, external CAD or GPU."""
    root = Path(root)
    root.mkdir(exist_ok=False, parents=True)
    start = perf_counter()
    response = calibration.load(calibrations)
    acquired = perf_counter() - start
    bank = make()
    counts = []
    times = []
    for fold, stem in ((1, "fit"), (2, "tune")):
        batch = bank.take(bank.fold == fold)
        samples, marks, cost = build(batch, response, threads)
        n = len(samples.x)
        m = len(marks.bits)
        same(
            np.array([n, m, samples.weights.sum()]),
            [(4744, 50, 179712), (1452, 18, 124416)][fold - 1],
            "panel size or weights",
        )
        samples.save(root / f"{stem}.npz")
        if fold == 1:
            marks.save(root / "marks.npz")
        counts.append(
            [
                fold,
                n,
                m,
                m * 896,
                m * 100352,
                int(samples.restricted.sum()),
                int(samples.full.sum()),
                *cost.effort,
            ]
        )
        times.append(
            [
                fold,
                threads,
                acquired,
                cost.geometry,
                cost.marks,
                cost.restricted,
                cost.full,
            ]
        )
    tsv(
        root / "construction.tsv",
        "fold drawings matrices first terminal d f paths classes tails pairs",
        counts,
    )
    tsv(
        root / "preparation.tsv",
        "fold workers read geometry marks restricted full",
        times,
    )


if __name__ == "__main__":
    cli = argparse.ArgumentParser(description=__doc__)
    cli.add_argument("output", type=Path)
    cli.add_argument("--threads", type=int, default=1)
    args = cli.parse_args()
    prepare(args.output, args.threads)
