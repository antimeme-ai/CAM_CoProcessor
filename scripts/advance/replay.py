"""Run a deployed student and its planner directly against recorded physical trials."""

import os
import subprocess
import time
from dataclasses import dataclass, field
from io import BytesIO
from pathlib import Path
from tempfile import TemporaryDirectory

import numpy as np

from .data import Bank, Fold, Goals, locate, require, same
from .decisions import First, Pairs, Second, edges
from .evaluation import Saved, cohorts
from .experiment import Timings
from .fit import arrays, write
from .forecast import export
from .network import predict, select
from .prices import Rows


def examples(actual, exact, blind, hybrid, strict):
    """Fixed cases in row-major order. Select both ends of a strict edge."""

    def at(mask):
        return tuple(map(int, np.unravel_index(mask.argmax(), actual.shape)))

    d = actual.astype(np.int64)
    gap = exact - d
    require(np.all(gap >= 0), "privileged bound exceeded")
    cases = [(1, 0, 0)]
    if gap.any():
        cases.append((2, *at(gap)))
    for k, target in ((3, blind), (5, hybrid)):
        diff = d - target
        if diff.max() > 0:
            cases.append((k, *at(diff)))
        if diff.min() < 0:
            cases.append((k + 1, *at(-diff)))
    if strict is not None:
        x, y = edges(d.shape[1])
        hit = (gap[:, x] == 0) & (gap[:, y] == 0)
        for k, limit in zip((7, 9), strict, strict=True):
            for miss in (0, 1):
                mask = (limit > 0) & (hit != miss)
                if mask.any():
                    i, j = at(mask)
                    cases.extend((k + miss, i, int(col[j])) for col in (x, y))
    return cases


@dataclass
class Runner:
    exe: Path
    model: Path
    costs: list = field(default_factory=list)

    def _invoke(self, mode, *args, data=b""):
        # The Python clock omits child processes. Measure them separately.
        t = time.perf_counter()
        before = os.times()
        result = subprocess.check_output(
            [self.exe, mode, self.model, *map(str, args)], input=data
        )

        after = os.times()
        wall = time.perf_counter() - t
        cpu = (
            after.children_user
            - before.children_user
            + after.children_system
            - before.children_system
        )
        if mode == "infer":
            k, count = 1, len(data) // 450
        elif mode == "plans":
            k, count = 2, len(data.splitlines())
        else:
            k, count = 3, 1
        self.costs.append((k, count, wall, cpu))
        return result

    def messages(self, bands):
        require(bands.dtype == np.uint8 and bands.shape[1:] == (225, 2), "band batch")
        return np.array(self._invoke("infer", data=bands.tobytes()).split(), dtype=int)

    def check_messages(self, bands, saved, student=None, rows=None):
        rng = np.random.default_rng(5504)
        n = len(bands)
        total = 0
        for ix in (
            np.arange(n),
            np.arange(n)[::-1],
            rng.integers(n, size=2003),
            np.array([3, 5, 7]),
            np.array([4]),
        ):
            x = bands[ix]
            codes = self.messages(x)
            same(codes, saved[ix], "native messages")
            if student is not None:
                same(codes, select(predict(x, student), rows.active), "Python messages")
            total += len(x)
        return total

    def plans(self, bank, rows):
        m = bank.menu
        query = "\n".join(map(str, m.ids)) + "\n"
        data = self._invoke("plans", data=query.encode("ascii"))
        plans = np.loadtxt(BytesIO(data), dtype=np.int64, skiprows=1, ndmin=2)
        choices = m.select(rows)[:, rows.active]
        expected = m.a[np.take_along_axis(m.entry, choices, axis=1).ravel()].copy()
        expected[:, 1] = np.tile(np.flatnonzero(rows.active), len(m.ids))
        same(plans, expected, "native A planner")
        return plans

    def replay(self, first, second, a, b, partition, code, total):
        m = first.menu.a
        index = np.flatnonzero((m[:, 0] == a) & (m[:, 1] == 0) & (m[:, 2] == partition))
        require(len(index) == 1, "missing A partition")
        t = first.at[index[0]]
        u = second.bt[locate(second.b_ids, b)]
        pairs = []
        for body, r in enumerate(t, 1):
            q = u[(u[:, 2] == r[11]) & (u[:, 3] == body)]
            require(len(q) == 1, "missing B handoff")
            data = self._invoke("live", a, b, body)
            raw = np.loadtxt(BytesIO(data), dtype=np.int64, skiprows=1, ndmin=2)
            same(raw[:, 0], [code, code], "native message")
            same(raw[:, 1:], np.stack((r, q[0])), "paid history")
            pairs.append(raw)
        out = np.stack(pairs)
        require(int(out[:, :, 13].sum()) == total, "declarations")
        return out


def _cases(folder, p, codes, rows, hybrid_codes, cohort):
    """Match the sample and both references before selecting any demonstrations."""

    def checked(k, plans, code):
        chosen, d, saved = arrays(folder / "pair" / f"{k}.npz")
        same(saved, code, "scored messages")
        same(chosen, plans, "scored plans")
        same(d, p.physical(plans).total, "scored totals")
        return d

    menu = p.plans(rows)
    d = checked(311, menu[:, codes], codes)
    blind = checked(5, p.plans(Rows.mean(p.second.loss)), np.empty(0, int))
    hybrid = checked(13, menu[:, hybrid_codes], hybrid_codes)
    chosen = menu[:, codes]
    limits = None
    path = folder / "strict.npz"
    require(path.is_file() == (cohort <= 3), "edge population")
    if cohort <= 3:
        limits = arrays(path)
        exact = p.edges()
        same(limits, (exact.tree, exact.opening), "strict deficits")
    samples = examples(d, p.exact, blind, hybrid, limits)
    for k, i, j in samples:
        yield (
            k,
            p.first.ids[i],
            p.second.ids[j],
            p.first.menu.a[chosen[i, j], 2],
            codes[j],
            d[i, j],
            p.exact[i, j],
            blind[i, j],
            hybrid[i, j],
        )


def verify(base, deploy, published, results, output, executable):
    """Fresh A planning and live checks on separate bodies, with no plan input."""
    timing = Timings()
    output.mkdir()
    g = Goals(base)
    forecasts = Saved.load(g, deploy, published)
    model = published / "311.bin"
    with TemporaryDirectory() as temp:
        path = Path(temp) / "311.bin"
        export(deploy, path)
        require(path.read_bytes() == model.read_bytes(), "different deployed student")
    student = None if 311 in forecasts.failures else arrays(deploy / "311.npz")
    rows = forecasts.book.rows
    native = Runner(executable, model)
    iterations = native.check_messages(
        g.bands(forecasts.ids), forecasts.forecast.code(311), student, rows
    )
    timing.end(1, iterations)
    ordinary = Bank(base, g, Fold.COMPARE)
    low = Bank(base, g, Fold.LOWERED)
    uniform = Bank(base, g, Fold.UNIFORM)
    dev = Bank(base, g, Fold.DEVELOPMENT)
    timing.end(2, len(forecasts.ids))
    for k, bank in enumerate((ordinary, low, dev), 3):
        plans = native.plans(bank, rows)
        timing.end(k, len(plans))
    cases = []
    for c, (a, b) in cohorts(g).items():
        a_bank = low if c == 3 else ordinary
        b_bank = uniform if c > 3 else ordinary
        pairs = Pairs(First(a_bank, a), Second(b_bank, b))
        f, h = forecasts.subset(b)
        codes = f.code(311)
        for data in _cases(results / str(c), pairs, codes, rows, h.codes, c):
            cases.append((c, *data))
    # Development cases have no assigned comparison outcomes.
    p = Pairs(First(dev), Second(dev))
    bands = g.bands(dev.b_ids)
    q = native.messages(bands)
    if student is not None:
        same(q, select(predict(bands, student), rows.active), "development messages")
    else:
        require(np.all(q == forecasts.book.fallback), "development fallback")
    menu = p.plans(rows)[:, q]
    d = p.physical(menu).total
    for a, b in [(901, j) for j in range(2193, 2197)] + [(8001, 8003), (8002, 8003)]:
        i, j = locate(p.first.ids, a), locate(p.second.ids, b)
        cases.append(
            (
                0,
                0,
                a,
                b,
                p.first.menu.a[menu[i, j], 2],
                q[j],
                d[i, j],
                p.exact[i, j],
                -1,
                -1,
            )
        )
    write(
        output / "cases.tsv",
        "cohort rule a b partition code total exact blind hybrid",
        cases,
    )
    timing.end(6, len(cases))
    traces = []
    seen = set()
    for c, _, a, b, part, code, total, *_ in cases:
        key = (int(a), int(b))
        if key in seen:
            continue
        seen.add(key)
        first = dev if c == 0 else low if c == 3 else ordinary
        second = dev if c == 0 else uniform if c > 3 else ordinary
        live = native.replay(first, second, a, b, part, code, total)
        traces.extend((a, b, *r) for r in live.reshape(-1, 19))
    write(
        output / "trials.tsv",
        "a b message goal kind entry body steps first y1 m1 last y2 m2 mask D P W V O probes",
        traces,
    )
    timing.end(7, len(traces) // 2)
    timing.save(output / "seconds.tsv")
    write(output / "native.tsv", "mode jobs wall cpu", native.costs)
