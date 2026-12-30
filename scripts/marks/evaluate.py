"""Observe the registered comparison drawings and assess previously issued prices."""

import argparse
from concurrent.futures import ThreadPoolExecutor
from hashlib import sha256
from pathlib import Path
from time import perf_counter

import numpy as np

from scripts.advance.data import MASKS, Bank, Fold, Goals, locate, require, same

from . import observer, physical_check, records, score, siblings
from .forecast import comparison, drawing_digest
from .material import tsv
from .value import BASE


def _inventory(path):
    for i, stem in enumerate(("a", "b", "open", "effort", "tracks"), 1):
        content = (path / f"{stem}.tsv").read_bytes()
        yield f"{i}\t{len(content)}\t{sha256(content).hexdigest()}"


def observe(batch, out, threads):
    """The observer receives original bands and numeric IDs only."""
    out.mkdir(exist_ok=False, parents=True)
    (out / "drawings.sha256").write_text(drawing_digest(batch) + "\n", encoding="ascii")
    start = perf_counter()
    observer.solve(batch.ids, batch.grid, out / "compare", threads)
    elapsed = perf_counter() - start
    tsv(
        out / "execution.tsv",
        "drawings workers seconds",
        [(len(batch.ids), threads, elapsed)],
    )
    lines = ["file\tbytes\tsha256", *_inventory(out / "compare")]
    (out / "inventory.tsv").write_text("\n".join(lines) + "\n", encoding="ascii")


def check_bank(batch, root):
    require(
        drawing_digest(batch)
        == (root / "drawings.sha256").read_text(encoding="ascii").strip(),
        "observed different drawings",
    )
    header = "file\tbytes\tsha256"
    require(
        [header, *_inventory(root / "compare")]
        == (root / "inventory.tsv").read_text(encoding="ascii").splitlines(),
        "different trials",
    )
    return records.measured(root, batch.ids)


def check_trials(batch, bank, forecasts):
    records.inspect(bank, batch.ids, batch.grid)
    for i in [13, 14]:
        same(
            forecasts.answer(i).counts,
            bank.d,
            "full-library forecast and physical solver disagree",
        )
    for i in [11, 12]:
        require(
            np.all(forecasts.answer(i).counts <= bank.d),
            "restricted maximum above full",
        )
    same(bank.b_ids, batch.ids, "physical work order")


def equivalent(batch, bank, predictions, j):
    edits = np.flatnonzero(batch.panel == 4)
    bases = locate(batch.ids, batch.parent[edits])
    require(np.all(batch.panel[bases] == 2), "missing parents")
    same(bank.b_ids, batch.ids, "edited drawing order")
    same(
        predictions[:, bases],
        predictions[:, edits],
        "changed price on equivalent bands",
    )
    same(bank.b[bases, :, 1:], bank.b[edits, :, 1:], "changed B plans")
    same(bank.bt[bases, :, 1:], bank.bt[edits, :, 1:], "changed B trials")
    same(j[bases], j[edits], "changed earned pieces")


def _counts(r):
    return np.column_stack(
        (
            r.first.sum(axis=1),
            r.completed.sum(axis=1),
            r.proposals.sum(axis=1),
            r.admitted.sum(axis=1),
            r.reachable.sum(axis=1),
            r.individual,
            r.individual_reachable,
        )
    )


def contacts(batch, q, a, out, workers):
    """Literal expansion of the 225 sites. All ordered pairs, including refusals."""
    require(isinstance(workers, int) and 1 <= workers <= 64, "audit workers")

    def check(index):
        r = physical_check.check(
            batch.grid[index], a.t, a.u, q.caps[index], q.needs[index], q.index[index]
        )
        return np.column_stack((_counts(r), _counts(r.cuts)))

    # Use contiguous slices where possible. Do not remove any drawings.
    where = np.array_split(np.arange(len(batch.ids)), min(len(batch.ids), workers))
    with ThreadPoolExecutor(max_workers=workers) as pool:
        data = np.vstack(list(pool.map(check, where)))
    names = "first complete proposed allowed reachable individual live"
    header = names + " " + " ".join(f"cut_{k}" for k in names.split())
    tsv(
        out / "admissions.tsv",
        f"id panel {header}",
        np.column_stack((batch.ids, batch.panel, data)),
    )
    tsv(
        out / "admission_totals.tsv",
        f"panel {header}",
        ((p, *data[batch.panel == p].sum(axis=0)) for p in np.unique(batch.panel)),
    )
    return data


def _work(batch, a, b, output):
    rows = []
    for panel in [0, *np.unique(batch.panel)]:
        if panel:
            k = batch.panel == panel
            work = b.effort.reshape(len(batch.ids), 21, 9)[k].reshape(-1, 9)
            tracks = b.bt[k].reshape(-1, 18)
        else:
            work = a.effort[a.effort[:, 1] == 1]
            tracks = a.at.reshape(-1, 18)
        rows.append(
            (
                panel,
                len(work),
                len(tracks),
                *work[:, 3:6].sum(axis=0),
                *tracks[:, [4, 12, 13, 15, 17]].sum(axis=0),
            )
        )
    tsv(
        output / "work.tsv",
        "panel solves trials openings representatives continuations paid declared survey protected probes",
        rows,
    )
    tsv(
        output / "support.tsv",
        "id " + " ".join(map(str, MASKS)),
        np.column_stack((batch.ids, b.d)),
    )


def _edits(panel, labels, predictions, dest):
    """Detached pairs keep the same K. A broader method can see other sites."""
    batch = panel.batch
    x = np.arange(0, len(batch.ids), 2)
    y = x + 1
    same(batch.ids[x], batch.parent[x], "unpaired detached B")
    same(batch.ids[y], batch.ids[x] + 1, "detached order")
    same(batch.parent[y], batch.ids[x], "detached parent")
    same(batch.group[y], batch.group[x], "split detached group")
    same(panel.inputs[x], panel.inputs[y], "detached key changed")
    bounds = siblings.bounds(panel.pairs, panel.choices, panel.j, x, y)
    # One two-drawing family per detached move.
    edges = siblings.Edges(
        3,
        batch.ids,
        batch.ids[x],
        batch.group[x],
        x,
        y,
        np.ones_like(x),
        np.zeros_like(x),
        np.ones_like(x),
        np.ones_like(x, bool),
    )
    # In the sibling summary zero denotes the aggregate. Detached groups start
    # at zero in the drawing manifest, so use 1..6 only for this edge report.
    from dataclasses import replace

    siblings._emit(
        replace(edges, groups=edges.groups + 1), bounds, labels, predictions, dest
    )


def assess(advance, physical, release, output, *, threads, workers):
    output.mkdir(exist_ok=False, parents=True)
    batch = comparison()
    costs = []
    start = perf_counter()

    def tick(n):
        nonlocal start
        now = perf_counter()
        costs.append((n, now - start))
        print("stage", n, "seconds", round(now - start, 3), flush=True)
        start = now

    q, forecasts = records.released(batch, release, threads)
    tick(1)
    g = Goals(advance)
    a = Bank(advance, g, Fold.COMPARE)
    require(len(a.menu.ids) == 576, "missing first drawings")
    b = check_bank(batch, physical)
    records.inspect(a, a.menu.ids, g.bands(a.menu.ids), first=True)
    check_trials(batch, b, forecasts)
    _work(batch, a, b, output)
    tick(2)
    contacts(batch, q, forecasts.answer(11), output, workers)
    tick(3)
    accounts = score.Accounts(a, b)
    equivalent(batch, b, forecasts.codes, accounts.j)
    tick(4)
    for number in [1, 2, 3]:
        ix = batch.panel == number
        current = score.restrict(accounts, batch.take(ix))
        sent = forecasts.codes[:, ix]
        dest = output / str(number)
        score.report(
            current, forecasts.labels, sent, forecasts.answer(11).counts[ix], dest
        )
        tick(3 + number * 2)
        if number <= 2:
            siblings.report(
                current.batch,
                current.pairs,
                current.choices,
                current.j,
                forecasts.labels,
                sent,
                dest / "edits",
            )
        else:
            _edits(current, forecasts.labels, sent, dest / "edits")
        tick(4 + number * 2)
    tsv(output / "seconds.tsv", "stage seconds", costs)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    commands = parser.add_subparsers(dest="action", required=True)
    solve = commands.add_parser("observe")
    solve.add_argument("physical", type=Path)
    solve.add_argument("--threads", type=int, default=1)
    judge = commands.add_parser("assess")
    judge.add_argument("advance", type=Path)
    judge.add_argument("physical", type=Path)
    judge.add_argument("output", type=Path)
    judge.add_argument("--release", type=Path, default=BASE / "marks")
    judge.add_argument("--threads", type=int, default=1, help="menu workers")
    judge.add_argument(
        "--workers", type=int, default=1, help="full-stock audit workers"
    )
    args = parser.parse_args()
    if args.action == "observe":
        observe(comparison(), args.physical, args.threads)
    else:
        assess(
            args.advance,
            args.physical,
            args.release,
            args.output,
            threads=args.threads,
            workers=args.workers,
        )


if __name__ == "__main__":
    main()
