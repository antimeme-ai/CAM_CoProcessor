"""Numerical wire reader, also used to probe the actual offline page."""

import os
import struct
import subprocess
from dataclasses import dataclass
from functools import lru_cache
from pathlib import Path

BASE = Path("docs/results/advance")
EXE = Path(os.environ.get("CARGO_TARGET_DIR", "target")) / "release" / "cam-advance"
GOALS = (*range(3921, 5073), *range(6001, 6025))
FIRST = (*(a for a in range(3921, 5073) if (a - 3921) % 384 < 192), *range(7001, 7097))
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


@lru_cache(maxsize=1272)
def standard(job):
    """Independent expansion of the three work shapes offered by the original lab."""
    lowered = 7001 <= job <= 7096
    uniform = 6001 <= job <= 6024
    if lowered:
        family, variant = divmod(job - 7001, 32)
        job = 3921 + 384 * family + variant
    if uniform:
        family, v = divmod(job - 6001, 8)
        demand, marker, second, delta = 15 + v % 2, v // 2, True, 0
    elif 3921 <= job <= 5072:
        family, v = divmod(job - 3921, 384)
        demand = (3, 5, 7, 10, 12, 14)[v // 32 % 6]
        marker, second, delta = v // 8 % 4, v >= 192, v // 4 % 2
    else:
        raise ValueError("drawing outside workbench")
    shape = (0, 1, -25) + ((-26,), (-1, -24), (-1, 25))[family]
    marks = ((-50, 50), (-1, 26), (-2, 2), (-50, -2, 26))
    lo, hi = bytearray(225), bytearray(225)

    def paint(center, value):
        for dx in range(-2, 3):
            r = 2 - abs(dx)
            for dy in range(-r, r + 1):
                hi[center + dx + 25 * dy] = value

    paint(104, 4 if lowered else 7)

    def work(c, required, target, mask):
        for i in shape:
            paint(c + i, target + int(not uniform))
        for i in required:
            lo[c + i] = target
        if not uniform:
            hi[c + 3 * int(bool(v & mask))] = target
            if not second:
                hi[c + (51 if v & 1 else -24)] = target - delta

    work(112, marks[marker // 2 if second else marker], demand, 2)
    if second:
        work(120, (1,) if marker % 2 else marks[0], demand - delta, 1)
    g = bytearray(450)
    g[::2], g[1::2] = lo, hi
    return bytes(g)


@lru_cache(maxsize=1)
def _commands():
    raw = (BASE / "commands.bin").read_bytes()
    if len(raw) != len(FIRST) * 70:
        raise ValueError("first commands")
    return raw


def _check_drawings(request, grids):
    a = struct.unpack_from("<H", request, 7)[0]
    if not ((3921 <= a <= 5072 and (a - 3921) // 192 % 2 == 0) or 7001 <= a <= 7096):
        raise ValueError("invalid first job")
    if grids[0] != standard(a):
        raise ValueError("different first drawing")
    if request[4] == 5:
        g = request[13:]
    else:
        b = struct.unpack_from("<H", request, 9)[0]
        if b not in GOALS:
            raise ValueError("invalid second job")
        g = standard(b)
    if grids[2] != g[1::2]:
        raise ValueError("different original ceilings")
    edited = bytearray(g)
    if request[4] != 5:
        last = -1
        for site, limit in zip(request[11::2], request[12::2]):
            if (site, limit) == (255, 0):
                last = 225
                continue
            if (
                not last < site < 225
                or not g[2 * site] <= limit <= 16
                or g[2 * site + 1] == limit
            ):
                raise ValueError("illegal edit")
            last = site
            edited[2 * site + 1] = limit
    if edited != grids[1]:
        raise ValueError("different second drawing")


def drawn(a, b, bands):
    if (
        not 3921 <= a <= 5072
        or ((a - 3921) // 192) % 2
        or not 1 <= b <= 0xFFFFFFFF
        or not isinstance(bands, bytes)
        or len(bands) != 450
        or any(lo > hi or hi > 16 for lo, hi in zip(bands[::2], bands[1::2]))
    ):
        raise ValueError("invalid first job, label or supplied bands")
    return struct.pack("<4sBHHI", b"CW01", 5, 1, a, b) + bands


# Enumerate the straight centerlines independently of the physical engine.
_CENTERS = tuple(25 * y + x for y in range(2, 7) for x in range(2, 23))
_LINES = tuple(
    (a, b)
    for a in _CENTERS
    for b in _CENTERS
    if (a // 25 == b // 25 and 0 <= b - a <= 4)
    or (a % 25 == b % 25 and 0 < b - a <= 100)
)


@lru_cache(maxsize=1370)
def _disc(line, radius):
    a, b = _LINES[line]
    cells = []
    for i in range(225):
        dx = max(0, a % 25 - i % 25, i % 25 - b % 25)
        dy = max(0, a // 25 - i // 25, i // 25 - b // 25)
        if dx * dx + dy * dy <= radius * radius:
            cells.append(i)
    return bytes(cells)


def _inspect(t, body, bands):
    z = bytearray(225)
    h = body - 1
    for step in t.steps:
        if step.code <= 225:
            start = end = step.code - 1
            depth = 0
            touch = b""
        else:
            d, line = divmod(step.code - 226, len(_LINES))
            depth = d + 1
            start, end = _LINES[line]
            touch = _disc(line, 1 + h // 4)
            low = min(z[i] for i in touch)
            q = low + (3 - h // 2 % 2) * max(0, depth - low - h % 2) // 3
            for i in touch:
                z[i] = max(z[i], q)
        if (
            (step.start, step.end, step.depth, step.touch) != (start, end, depth, touch)
            or z != step.surface
            or z[end] != step.reading
        ):
            raise ValueError("step not obtained from command and body")
    if any(v > cap for v, cap in zip(z, bands[1::2])):
        raise ValueError("protected loss")
    diff = [v - lo for v, lo in zip(z, bands[::2])]
    if (t.remaining, t.optional) != (
        sum(-d for d in diff if d < 0),
        sum(d for d in diff if d > 0),
    ):
        raise ValueError("incorrect survey")


def run(request, exe=EXE):
    return subprocess.check_output([exe, "lab"], input=request)


class Reader:
    def __init__(self, request, response):
        if (
            not request.startswith(b"CW01")
            or len(request) < 7
            or not response.startswith(b"CR01" + request[4:])
        ):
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
    def read(cls, r, identity, prior, bands):
        key, first, n = r.get("BHB")
        if identity != key or n > 4:
            raise ValueError("tree identity or shape")
        branches = tuple(r.get("2BH") for _ in range(n))
        trials = dict(Trial.read(r, prior) for _ in range(prior.bit_count()))
        if tuple(trials) != tuple(b for b in range(1, 9) if (1 << (b - 1)) & prior):
            raise ValueError("entry support")
        for h, t in trials.items():
            _inspect(t, h, bands)
        requests = {}
        groups = {}
        complete = {}

        def offer(prefix, code):
            if requests.setdefault(prefix, code) != code:
                raise ValueError("different actions after identical observations")

        for h, t in trials.items():
            prefix = ()
            complete[()] = not any(bands[::2])
            for step in t.steps:
                offer(prefix, step.code)
                prefix += (step.reading,)
                groups[prefix] = groups.get(prefix, 0) | (1 << (h - 1))
                if prefix not in complete or complete[prefix]:
                    complete[prefix] = all(
                        z >= lo for z, lo in zip(step.surface, bands[::2])
                    )
            offer(prefix, 0)
        if first != requests[()] or any(
            finished and requests[k] for k, finished in complete.items()
        ):
            raise ValueError("opening or mandatory stop")
        expected = tuple(
            sorted((k[0], m, requests[k]) for k, m in groups.items() if len(k) == 1)
        )
        if branches != expected:
            raise ValueError("wrong reply branches")
        for t in trials.values():
            prefix = ()
            for step in t.steps:
                prefix += (step.reading,)
                if groups[prefix] != step.mask:
                    raise ValueError("wrong observation set")
            if t.declared != complete[prefix]:
                raise ValueError("incorrect declaration")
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
    forecast: Forecast | None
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
        extra = ()
        if (
            len(request) != (463 if request[4] == 5 else 15)
            or request[5:7] != b"\x01\x00"
        ):
            raise ValueError("expected one paired request")
        if request[4] == 5:
            drawn(*struct.unpack_from("<HI", request, 7), request[13:])
            predict = None
        elif request[4] in (2, 4):
            predict = Forecast.read(r)
            if request[4] == 4:
                extra = (Forecast.read(r), *r.get("225s225s"))
        else:
            raise ValueError("expected a pair")
        grids = r.get("450s450s225s")
        _check_drawings(request, grids)
        a, b, _ = grids
        if any(
            lo > cap or cap > 16 for g in (a, b) for lo, cap in zip(g[::2], g[1::2])
        ):
            raise ValueError("invalid band")
        before = {k: Tree.read(r, k, 255, a) for k in CODES}
        after = {m: Tree.read(r, m, m, b) for m in SUPPORTS}
        r.end()
        result = cls(predict, *grids, before, after, *extra)
        counts = tuple(
            sum(t.declared for t in tree.trials.values()) for tree in after.values()
        )
        best = result.total(8)
        if any(result.total(k) > best for k in CODES[:-1]):
            raise ValueError("privileged plan lost")
        job = struct.unpack_from("<H", request, 7)[0]
        offset = 70 * FIRST.index(job)
        for i, k in enumerate(CODES[:-1]):
            if before[k].commands() != struct.unpack_from(
                "<5H", _commands(), offset + 10 * i
            ):
                raise ValueError("different plan for price")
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
