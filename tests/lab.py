"""Numerical wire reader, also used to probe the actual offline page."""

import os
import struct
import subprocess
from dataclasses import dataclass
from pathlib import Path

BASE = Path("docs/results/advance")
EXE = Path(os.environ.get("CARGO_TARGET_DIR", "target")) / "release" / "cam-advance"
GOALS = (*range(3921, 5073), *range(6001, 6025))
CODES = (0, 1, 2, 4, 5, 6, 7, 8)
SUPPORTS = (
    1,
    2,
    4,
    6,
    8,
    12,
    16,
    17,
    32,
    34,
    64,
    68,
    96,
    102,
    128,
    136,
    192,
    196,
    204,
    238,
    255,
)


def build():
    subprocess.run(["cargo", "build", "--quiet", "--release", "--bins"], check=True)


def edit(b, *changes):
    return struct.pack(
        "<H4B",
        b,
        *(i for xy in (*changes, *([(255, 0)] * (2 - len(changes)))) for i in xy),
    )


def batch(*jobs):
    return struct.pack("<4sBH", b"CW01", 1, len(jobs)) + b"".join(jobs)


def pair(a, b, *changes):
    return struct.pack("<4sBHH", b"CW01", 2, 1, a) + edit(b, *changes)


def run(request):
    return subprocess.check_output([EXE, "lab"], input=request)


class Reader:
    def __init__(self, request, response):
        if not response.startswith(b"CR01" + request[4:]):
            raise ValueError("unexpected response")
        self.raw = response
        self.i = len(request)

    def get(self, form):
        fields = struct.unpack_from("<" + form, self.raw, self.i)
        self.i += struct.calcsize("<" + form)
        return fields

    def end(self):
        if self.i != len(self.raw):
            raise ValueError("trailing bytes")


@dataclass(frozen=True)
class Forecast:
    student: int
    hybrid: int
    parts: int
    distance: int
    n: int
    sums: tuple
    declarations: tuple

    @classmethod
    def read(cls, reader):
        return cls(*reader.get("3B2H"), reader.get("12H"), reader.get("21B"))


def forecasts(*jobs):
    raw = batch(*jobs)
    reader = Reader(raw, run(raw))
    result = [Forecast.read(reader) for _ in jobs]
    reader.end()
    return result


@dataclass(frozen=True)
class Step:
    code: int
    start: int
    end: int
    depth: int
    reading: int
    mask: int
    touch: bytes
    surface: bytes

    @classmethod
    def read(cls, r):
        *values, n = r.get("H6B")
        return cls(*values, *r.get(f"{n}s225s"))


@dataclass(frozen=True)
class Trial:
    mask: int
    declared: int
    remaining: int
    lost: int
    optional: int
    steps: tuple

    @classmethod
    def read(cls, r):
        body, n, *score = r.get("4B3H")
        return body, cls(*score, tuple(Step.read(r) for _ in range(n)))

    def track(self, body):
        fields = [v for s in self.steps for v in (s.code, s.reading, s.mask)]
        return (
            body,
            len(self.steps),
            *fields,
            *([0] * (6 - len(fields))),
            self.mask,
            self.declared,
            int(self.remaining == 0),
            self.remaining,
            self.lost,
            self.optional,
            sum(s.depth == 0 for s in self.steps),
        )


@dataclass(frozen=True)
class Tree:
    first: int
    branches: tuple
    trials: dict

    @classmethod
    def read(cls, r, identity, prior):
        key, first, n = r.get("BHB")
        if identity != key or n > 4:
            raise ValueError("tree identity or shape")
        branches = tuple(r.get("2BH") for _ in range(n))
        trials = dict(Trial.read(r) for _ in range(prior.bit_count()))
        if tuple(trials) != tuple(b for b in range(1, 9) if (1 << (b - 1)) & prior):
            raise ValueError("entry support")
        return cls(first, branches, trials)

    def commands(self):
        return (
            self.first,
            *(c for _, _, c in self.branches),
            *([0] * (4 - len(self.branches))),
        )

    def partition(self):
        return sum(
            ((t.mask & -t.mask).bit_length() - 1) << (3 * (i - 1))
            for i, t in self.trials.items()
        )


@dataclass
class Experiment:
    forecast: Forecast
    a: bytes
    b: bytes
    original: bytes
    before: dict
    after: dict

    @classmethod
    def read(cls, request, response):
        r = Reader(request, response)
        predict = Forecast.read(r)
        grids = r.get("450s450s225s")
        before = {k: Tree.read(r, k, 255) for k in CODES}
        after = {m: Tree.read(r, m, m) for m in SUPPORTS}
        r.end()
        return cls(predict, *grids, before, after)

    def joined(self, k, body):
        a = self.before[k].trials[body]
        return a, self.after[a.mask].trials[body]

    def score(self, k):
        return tuple(
            sum(t.declared for t in piece)
            for piece in zip(*(self.joined(k, b) for b in range(1, 9)))
        )

    def total(self, k):
        return sum(self.score(k))
