"""Export task summaries, exact charges, diagnostic records and matched contrasts."""

import argparse
from contextlib import ExitStack
from pathlib import Path

import numpy as np

from . import compare, evaluate, records, registry, sealed, statistics, tables


def _read(path, header):
    with path.open(encoding="ascii") as f:
        if f.readline().rstrip("\n").split("\t") != header.split():
            raise ValueError("unexpected timing columns")
    data = np.loadtxt(path, skiprows=1, delimiter="\t", ndmin=2)
    if (
        data.shape[1] != len(header.split())
        or not np.isfinite(data).all()
        or np.any(data < 0)
    ):
        raise ValueError("invalid timing data")
    return data


def timing(job, inputs, issued):
    """Check identities and counts. Times are outside the numerical release."""
    src = job.folder(inputs)
    dst = job.folder(issued)
    times = _read(dst / "2.tsv", "fit count methods prices compile_s")
    models = registry.fits(job.n)
    b = len(job.ids)
    addresses = np.array(
        [[m.key, b * m.starts, len(registry.versions(m, job.n)), 2] for m in models]
    )
    if not np.array_equal(times[:, :4], addresses):
        raise ValueError("incorrect timing address or compilation count")
    rows = []
    for group in range(2):
        data = _read(src / f"{group}.tsv", "fit count prepare_s train_s reload_s")
        subset = [m for m in models if (m.arm >= 30) == bool(group)]
        keys = [[0, 0]] + [[m.key, b * m.starts] for m in subset]
        if not np.array_equal(data[:, :2], keys) or np.any(data[0, 3:]):
            raise ValueError("incomplete or mislabelled training times")
        rows.append((group, 0, 0, 0, 0, data[0, 2], 0, 0, 0))
        for m, t in zip(subset, data[1:], strict=True):
            i = models.index(m)
            fit, count, views, fees = addresses[i]
            rows.append(
                (group, fit, count, views, count * views * fees, *t[2:], times[i, -1])
            )
    return rows


def _check(jobs, archive, ledger, inputs, issued):
    timings = []
    for j, k in enumerate(jobs):
        rows = timing(k, inputs, issued)
        if (
            sum(r[2] for r in rows) != ledger.totals[j, 0]
            or sum(r[4] for r in rows) != ledger.totals[j, 2]
        ):
            raise ValueError("timings do not cover the release")
        statuses = archive[k].valid
        failed = 0
        for model in registry.fits(k.n):
            variants = registry.versions(model, k.n)
            active = statuses[:, sealed.where(k.n, variants[0])]
            failed += (~active).sum()
            for m in variants[1:]:
                if not np.array_equal(active, statuses[:, sealed.where(k.n, m)]):
                    raise ValueError("one fit delivered multiple validity records")
        if failed != ledger.totals[j, 1]:
            raise ValueError("missing model failure")
        timings.extend([(*k.header, r[0], r[1], *r[2:]) for r in rows])
    return timings


def run(inputs, issued, bills, root, panel, expected, scored):
    if not expected or not scored:
        raise ValueError("supply the expected release and score checksums")
    ledger = sealed.Ledger.open(issued, panel, expected)
    jobs = records.jobs(panel)
    tag = records.stamp(*records.read(bills / "0.npz", 3)).tobytes().hex()
    if tag != scored:
        raise ValueError("unexpected evaluation checksum")
    archive = evaluate.validated(bills, ledger)
    times = _check(jobs, archive, ledger, inputs, issued)
    root.mkdir(exist_ok=False, parents=True)
    results = []
    failures = int(ledger.totals[:, 1].sum())
    with ExitStack() as stack:
        t = tables.Tables(stack, root)
        write = tables.table(
            stack,
            root / "timing.tsv",
            "panel budget block group fit count methods policies prepare_s train_s reload_s compile_s",
        )
        for row in times:
            write(*row)
        challenge = tables.table(
            stack,
            root / "challenge.tsv",
            "panel family primary rival mean low high transfer passes failures promotion",
        )
        for size in sorted({j.n for j in jobs}):
            for family in range(2):
                cohort = statistics.gather(archive, family, size)
                t.acquired(cohort)
                for draw in range(2):
                    t.prices(cohort, draw)
                    pair = []
                    for fee in registry.FEES:
                        a = compare.assess(cohort, fee, draw)
                        t.condition(cohort, a)
                        pair.append(a)
                    if size == 512 and not draw:
                        results.extend(compare.conditions(*pair))
                print(
                    f"budget={size} family={family} tasks={cohort.tasks} logs={cohort.repeats}",
                    flush=True,
                )
        passed = compare.promote(results, failures, panel)
        for x in results:
            challenge(
                panel,
                x.family,
                registry.PRIMARY.key,
                x.rival.key,
                x.mean,
                x.low,
                x.high,
                x.transfer,
                int(x.passes),
                failures,
                int(passed),
            )
    with (root / "identity.tsv").open("x", encoding="ascii") as f:
        print(
            "panel",
            "release",
            "evaluation",
            "fits",
            "failures",
            "policies",
            "changed",
            "active",
            "promotion",
            sep="\t",
            file=f,
        )
        print(
            panel,
            expected,
            scored,
            *ledger.totals.sum(0),
            int(passed),
            sep="\t",
            file=f,
        )
    print(
        "named comparisons satisfied",
        sum(x.passes for x in results),
        "of",
        len(results),
    )
    print("recommend embedding", passed)
    return passed


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("inputs", type=Path)
    parser.add_argument("issued", type=Path)
    parser.add_argument("bills", type=Path)
    parser.add_argument("root", type=Path)
    parser.add_argument("--panel", type=int, choices=(0, 1, 2), required=True)
    parser.add_argument("--expected", required=True)
    parser.add_argument("--scored", required=True)
    run(**vars(parser.parse_args()))


if __name__ == "__main__":
    main()
