"""Summarize why the first messages succeeded or failed, without selecting models."""

import csv

import numpy as np

from .contrasts import members
from .data import CHARGE, PARTS, Goals, Menu, locate, require, same, table
from .decisions import edges
from .evaluation import Saved, cohorts
from .fit import arrays, write
from .forecast import schedule
from .prices import Projection, Rows


def parent_utility(actual):
    """What can varying a message within a single family of siblings buy?"""
    require(len(actual) > 0 and len(actual) % 4 == 0, "whole sibling sets")
    active = actual != np.iinfo(np.int64).min
    require(active[0].any() and np.all(active == active[0]), "varying code supply")
    v = actual[:, active[0]]
    require(np.all((v >= 0) & (v <= 1 << 40)), "invalid declarations")
    by_parent = v.reshape(len(v) // 4, 4, -1)
    return by_parent.sum(axis=1).max(axis=1), by_parent.max(axis=2).sum(axis=1)


def switches(codes):
    x, y = edges(len(codes))
    different = codes[x] != codes[y]
    return int(different.sum()), int(different.reshape(-1, 4).any(axis=1).sum())


def group_totals(d, exact, a, b):
    require(
        d.shape == exact.shape == (len(a), len(b)) and np.all(d <= exact), "outcomes"
    )
    for x in (0, 1):
        for y in (0, 1):
            use = (a[:, None] == x) & (b == y)
            got = d[use].sum()
            want = exact[use].sum()
            yield (
                x,
                y,
                int(use.sum()),
                int(got),
                int(want) - int(got),
                int((exact[use] == d[use]).sum()),
            )


def errors(truth, forecast, mask):
    require(
        forecast.active.all()
        and truth.shape == forecast.h.shape
        and mask.dtype == bool
        and mask.any(),
        "price error inputs",
    )
    d = forecast.h[mask] / forecast.n[mask, None] - truth[mask]
    return (
        len(d),
        int((d == 0).all(axis=1).sum()),
        float(np.abs(d).mean()),
        float((d * d).mean()),
    )


def _fit_records(training, path):
    run = training / "runs"
    for j, name in enumerate(("diagnostics", "penalties")):
        first = None
        records = []
        for row in schedule(training / "deploy"):
            if row[-1]:
                continue
            with (run / str(row[3]) / (name + ".tsv")).open() as f:
                names = f.readline().split()
                if first is None:
                    first = names
                require(first == names, "changed output layout")
                for line in f:
                    fields = line.split()
                    require(len(names) == len(fields), "diagnostic fields")
                    if j or int(fields[2]) == 0:
                        records.append((row[0], *fields))
        require(first, "no successful fits")
        write(path / (name + ".tsv"), "model " + " ".join(first), records)


def _costs(f, h, book, truth, meta):
    for k, target in [*f.wide.items(), (13, h.wide)]:
        choices = h.codes if k == 13 else f.code(k)
        actual = Rows(book.rows.n[choices], book.rows.h[choices])
        for t in (0, 1, 2):
            use = np.ones(len(truth), bool) if not t else meta[:, 3] == t
            if use.any():
                for constrained, x in enumerate((target, actual)):
                    yield (k, t, constrained, *errors(truth, x, use))


def records(folder, cohort, a, b, forecast, hybrid, book):
    """Reject missing policies, shifted jobs and mismatched plan/score pairs."""
    root = folder / "pair"
    methods = {j for group in members(cohort).values() for j in group}
    same(
        sorted(file.name for file in root.glob("*.npz")),
        sorted(f"{j}.npz" for j in methods),
        "policy files",
    )
    plans, next_ids, loss, k, _, _ = arrays(folder / "positions.npz")
    m = Menu(plans)
    same(m.ids, a, "menu identity")
    same(next_ids, b, "goal identity")
    part = locate(PARTS, m.a[:, 2])
    h = loss @ CHARGE.T
    controls = table(folder / "second.tsv", 8)
    codes = {
        **forecast.codes,
        7: Projection(m, book.seven).scores(loss).argmax(axis=1),
        8: controls[:, 5],
        10: forecast.code(9),
        13: hybrid.codes,
        14: controls[:, 6],
    }
    with (folder / "summary.tsv").open() as stream:
        scores = {
            int(r["method"]): int(r["total"])
            for r in csv.DictReader(stream, delimiter="\t")
        }
    require(scores.keys() == methods, "missing totals")
    for j in sorted(methods):
        rows, d, code = arrays(root / f"{j}.npz")
        require(
            rows.shape in ((len(a), 1), (len(a), len(b)))
            and rows.dtype.kind in "iu"
            and np.all((0 <= rows) & (rows < len(plans))),
            "policy rows",
        )
        require(np.all(m.a[rows, 0] == a[:, None]), "changed first goal")
        expected = m.a[rows, 8] + k - h[np.arange(len(b)), part[rows]]
        same(d, expected, "policy totals")
        coded = 7 <= j <= 14 or 100 <= j < 2000
        require(
            code.shape == ((len(b),) if coded else (0,))
            and code.dtype.kind in "iu"
            and np.all((0 <= code) & (code < 8)),
            "policy message count",
        )
        if coded:
            same(code, codes[j], "messages differ from selected policy")
        require(int(d.sum()) == scores[j], "policy outcome label")
        yield j, d, code


def diagnose(base, training, published, results, output):
    g = Goals(base)
    saved = Saved.load(g, training / "deploy", published)
    output.mkdir()
    _fit_records(training, output)
    cost = []
    profiles = []
    parents = []
    use = []
    for c, (first, jobs) in cohorts(g).items():
        folder = results / str(c)
        root = folder / "pair"
        f, h = saved.subset(jobs)
        _, b, loss, _, actual, _ = arrays(folder / "positions.npz")
        same(b, jobs, "positions")
        meta = g.meta(b)
        if c in (1, 4, 5):
            cost.extend((c, *r) for r in _costs(f, h, saved.book, loss, meta))
        a = table(folder / "first.tsv", 2)
        b = table(folder / "second.tsv", 8)
        same(a[:, 0], first, "first jobs")
        same(b[:, 0], jobs, "next jobs")
        exact = arrays(root / "6.npz")[1]
        if c <= 3:
            common, best = parent_utility(actual)
            deficit = best - common
            parents.extend(
                (c, *x) for x in zip(jobs[::4], common, best, deficit, strict=True)
            )
        for k, d, code in records(folder, c, first, jobs, f, h, saved.book):
            profiles.extend(
                (c, k, *r) for r in group_totals(d, exact, a[:, 1], b[:, 2])
            )
            if c <= 3 and len(code):
                sums = d.sum(axis=0, dtype=np.int64).reshape(-1, 4).sum(axis=1)
                regret = best - sums
                use.append(
                    (
                        c,
                        k,
                        *np.bincount(code, minlength=8),
                        *switches(code),
                        regret[deficit == 0].sum(),
                        regret[deficit > 0].sum(),
                        (sums > common).sum(),
                        (sums < common).sum(),
                    )
                )
    write(
        output / "costs.tsv", "cohort method topology projected b exact mae mse", cost
    )
    write(
        output / "profiles.tsv",
        "cohort method new_a new_b pairs total regret optimal",
        profiles,
    )
    write(output / "parents.tsv", "cohort parent common separate deficit", parents)
    write(
        output / "messages.tsv",
        "cohort method n0 n1 n2 n3 n4 n5 n6 n7 edges parents equal_gap other_gap above below",
        use,
    )
