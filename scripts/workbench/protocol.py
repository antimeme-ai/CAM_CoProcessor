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


def run(request, exe=EXE):
    return subprocess.check_output([exe, "lab"], input=request)


class Reader:
    def __init__(self, request, response):
        if not response.startswith(b"CR01" + request[4:]):
            raise ValueError("unexpected response")
        self.raw = response
        self.i = len(request)

    def get(self, form):
        size = struct.calcsize("<" + form)
        if self.i + size > len(self.raw):
            raise ValueError("short lab response")
        fields = struct.unpack_from("<" + form, self.raw, self.i)
        self.i += size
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
        f = cls(*reader.get("3B2H"), reader.get("12H"), reader.get("21B"))
        if f.student not in CODES[:-1] or f.hybrid not in CODES[:-1]:
            raise ValueError("inactive forecast")
        if not (
            1 <= f.parts <= 4 and 1 <= f.n <= 1532 and all(h <= 8 * f.n for h in f.sums)
        ):
            raise ValueError("geometry forecast")
        if f.parts == 1:
            if f.distance >= 65535 or f.declarations != (255,) * 21:
                raise ValueError("nearest forecast")
        elif (
            f.distance != 65535
            or f.n != 1
            or any(
                n > m.bit_count() for n, m in zip(f.declarations, SUPPORTS, strict=True)
            )
        ):
            raise ValueError("exact forecast")
        return f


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
        step = cls(*values, *r.get(f"{n}s225s"))
        if not (
            1 <= step.code <= 11185
            and max(step.start, step.end, *step.touch) < 225
            and step.depth <= 16
            and step.reading <= 16
            and max(step.surface) <= 16
            and step.surface[step.end] == step.reading
            and (step.code <= 225) == (step.depth == 0) == (n == 0)
        ):
            raise ValueError("invalid physical step")
        return step


@dataclass(frozen=True)
class Trial:
    mask: int
    declared: int
    remaining: int
    lost: int
    optional: int
    steps: tuple

    @classmethod
    def read(cls, r, prior):
        body, n, mask, declared, remaining, lost, optional = r.get("4B3H")
        if not (
            1 <= body <= 8
            and n <= 2
            and declared in (0, 1)
            and not lost
            and not (declared and remaining)
        ):
            raise ValueError("invalid trial outcome")
        steps = tuple(Step.read(r) for _ in range(n))
        for step in steps:
            if step.mask & ~prior or not step.mask & (1 << (body - 1)):
                raise ValueError("invalid observation group")
            prior = step.mask
        if mask != prior:
            raise ValueError("invalid terminal support")
        return body, cls(mask, declared, remaining, lost, optional, steps)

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
        trials = dict(Trial.read(r, prior) for _ in range(prior.bit_count()))
        if tuple(trials) != tuple(b for b in range(1, 9) if (1 << (b - 1)) & prior):
            raise ValueError("entry support")
        for t in trials.values():
            if t.steps:
                start = t.steps[0]
                second = t.steps[1].code if len(t.steps) > 1 else 0
                if (
                    start.code != first
                    or (start.reading, start.mask, second) not in branches
                ):
                    raise ValueError("branch and paid requests disagree")
            elif first:
                raise ValueError("missing first action")
            group = [s for b, s in trials.items() if t.mask & (1 << (b - 1))]
            if any(s.mask != t.mask for s in group) or t.declared != int(
                all(s.remaining == 0 for s in group)
            ):
                raise ValueError("inconsistent observation group")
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
    reduced: Forecast | None = None
    limits: bytes | None = None
    original_limits: bytes | None = None

    @classmethod
    def read(cls, request, response):
        r = Reader(request, response)
        predict = Forecast.read(r)
        extra = ()
        if request[4] == 4:
            extra = (Forecast.read(r), *r.get("225s225s"))
        elif request[4] != 2:
            raise ValueError("expected a pair")
        grids = r.get("450s450s225s")
        before = {k: Tree.read(r, k, 255) for k in CODES}
        after = {m: Tree.read(r, m, m) for m in SUPPORTS}
        r.end()
        result = cls(predict, *grids, before, after, *extra)
        counts = tuple(
            sum(t.declared for t in tree.trials.values()) for tree in after.values()
        )
        for view in (predict, result.reduced):
            if view is not None and view.parts != 1 and view.declarations != counts:
                raise ValueError("physical and exact forecasts disagree")
        return result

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
