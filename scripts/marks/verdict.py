"""Paired averages and strict victories on the actual pieces, with integer denominators."""

import argparse
from pathlib import Path

import numpy as np

from scripts.advance.data import require, same, table

from . import score
from .material import tsv
from .train import SEEDS
from .value import BASE

_FIXED = tuple(range(1, 23))


def wins(delta):
    """Rows are paired starts. Columns are geometric groups under a fixed weighting."""
    require(
        delta.ndim == 2
        and delta.shape[0] == 5
        and delta.shape[1] > 0
        and delta.dtype.kind == "i",
        "expected five signed paired comparisons",
    )
    starts = delta.sum(axis=1)
    groups = delta.sum(axis=0)
    total = starts.sum()

    def signs(x):
        return ((x > 0).sum(), (x == 0).sum(), (x < 0).sum())

    ok = total > 0 and (starts > 0).sum() >= 4 and 2 * (groups > 0).sum() > len(groups)
    return int(total), *signs(starts), *signs(groups), int(ok)


def gap(total, n, blind, ceiling):
    """No percentage and no answer to the halfway question without headroom."""
    earn = int(total) - n * int(blind)
    room = n * (int(ceiling) - int(blind))
    return earn, room, int(2 * earn >= room) if room > 0 else -1


def _bounds(r, keys):
    """Both selected policies remain available under either weighting."""
    factor, remainder = np.divmod(r[:, 0, 1:, 4], r[:, 0, 1:, 3])
    require(not remainder.any(), "fractional group weights")
    require(
        not (r[:, :, 1:, 5:] % factor[:, None, :, None]).any(), "fractional outcomes"
    )
    require(
        (r[:, :, :, 5] <= 9216 * r[:, :, :, 4]).all(), "more declarations than pieces"
    )
    totals = r[:, :, :, 5]

    def get(label):
        return totals[:, np.flatnonzero(keys == label)[0], :]

    weight = r[:, :, :, 4]
    limit = 4608 * weight
    a, b, both, known = [r[:, :, :, j] for j in (6, 12, 18, 19)]
    for j in [6, 12]:
        declared, passed, paid, probes = [r[:, :, :, j + k] for k in (0, 1, 3, 5)]
        require((declared <= passed).all() and (passed <= limit).all(), "survey bound")
        require(
            (probes <= paid).all() and (paid <= 2 * limit).all(), "interaction bound"
        )
    require(
        (both <= np.minimum(a, b)).all()
        and (a + b <= limit + both).all()
        and (known <= limit).all(),
        "joint counts",
    )
    if 1 in keys and 15 in keys:
        require((get(1)[:, 0] <= get(15)[:, 0]).all(), "above fixed price")
    codes = (keys <= 17) | (keys >= 100)
    require((totals <= get(19)[:, None, :]).all(), "above exact plan")
    require((totals[:, codes] <= get(17)[:, None, :]).all(), "above best price")
    if 16 in keys:
        same_key = ((keys <= 16) | (keys >= 100)) & ~np.isin(keys, [3, 5, 6, 13, 14])
        require(
            (totals[:, same_key, 0] <= get(16)[:, 0, None]).all(), "above key bound"
        )
    blind = np.isin(keys, [1, 15, 20, 21, 22])
    require((totals[:, blind, 0] <= get(18)[:, 0, None]).all(), "above blind bound")
    for label in (15, 16, 18):
        if label not in keys:
            continue
        own = get(label)
        other = (own[::-1, 1:] // factor[::-1]) * factor
        require((own[:, 0] >= other.sum(axis=1)).all(), "inferior hindsight policy")


def reconcile(rows, fixed=_FIXED, arms=13):
    """Check all groups before building a leaderboard or counting a win."""
    keys = np.array([*fixed, *(100 * a + k for a in range(1, arms + 1) for k in SEEDS)])
    require(
        rows.ndim == 2
        and rows.shape[1] == 20
        and rows.dtype.kind == "i"
        and np.all(rows[:, 3:] >= 0)
        and np.all(rows[:, 3:5] <= 1_000_000)
        and np.all(rows[:, 5:] <= 1_000_000_000_000),
        "invalid score dimensions or values",
    )
    groups = np.unique(rows[:, 2])
    require(len(groups) > 1 and groups[0] == -1, "expected aggregate then groups")
    n = len(groups)
    same(np.unique(rows[:, 1]), keys, "list of scored policies")
    r = rows[np.lexsort((rows[:, 2], rows[:, 1], rows[:, 0]))].reshape(
        2, len(keys), n, 20
    )
    same(
        r[:, :, :, :3].reshape(-1, 3),
        [[w, k, g] for w in [0, 1] for k in keys for g in groups],
        "incomplete methods or groups",
    )
    same(r[:, :, 0, 3:], r[:, :, 1:, 3:].sum(axis=2), "group payments")
    same(r[:, :, :, 5], r[:, :, :, 6] + r[:, :, :, 12], "A plus B")
    require(
        (r[:, :, :, 3:5] == r[:, 0:1, :, 3:5]).all() and (r[:, :, :, 3:5] > 0).all(),
        "mixed job weights",
    )
    same(r[0, 0, :, 3], r[1, 0, :, 3], "different populations")
    same(r[0, 0, :, 3], r[0, 0, :, 4], "wrong pooled weights")
    require((r[1, 0, 1:, 4] == r[1, 0, 1, 4]).all(), "unequal group weights")
    _bounds(r, keys)
    # Hindsight fixed, grouped and blind decisions can change with weights.
    stable = ~np.isin(keys, [15, 16, 18])
    p, q = r[0, stable, 1:], r[1, stable, 1:]
    same(p[:, :, 5:] * q[:, :, 4:5], q[:, :, 5:] * p[:, :, 4:5], "changed fixed answer")
    result = []
    pairs = []
    details = []
    for weight in [0, 1]:
        raw = r[weight]
        full = raw[len(fixed) :].reshape(arms, 5, n, 20)
        blind = raw[fixed.index(18), 0, 5]
        best = raw[fixed.index(17), 0, 5]
        exact = raw[fixed.index(19), 0, 5]
        require(max(int(blind), int(best)) <= exact, "privileged bound")
        for method, rows_here in [
            *((k, raw[i : i + 1]) for i, k in enumerate(fixed)),
            *((100 * (i + 1), data) for i, data in enumerate(full)),
        ]:
            starts = len(rows_here)
            total = rows_here[:, 0, 5:].sum(axis=0)
            earned, room, half = gap(total[0], starts, blind, best)
            result.append(
                (
                    weight,
                    method,
                    starts,
                    *raw[0, 0, 3:5],
                    total[0],
                    starts * blind,
                    starts * best,
                    earned,
                    room,
                    half,
                    starts * exact - total[0],
                    *total[1:],
                )
            )
        for i in range(1, arms):
            delta = full[0, :, 1:, 5] - full[i, :, 1:, 5]
            rival = 100 * (i + 1)
            pairs.append((weight, rival, *wins(delta)))
            for seed, a, b in zip(SEEDS, full[0], full[i], strict=True):
                for left, right in zip(a[1:], b[1:], strict=True):
                    details.append(
                        (weight, rival, seed, *left[2:6], right[5], left[5] - right[5])
                    )
    return result, pairs, details


def _read(path):
    header = "weight method group drawings mass " + score._VALUE
    with path.open(encoding="ascii") as f:
        require(f.readline().split() == header.split(), "wrong score columns")
        return np.loadtxt(f, delimiter="\t", comments=None, dtype=np.int64, ndmin=2)


def failures(f, models, budget, bad):
    from .selection import selection

    selection(f, models, budget)
    require(
        bad.shape == (65, 4)
        and np.isin(bad[:, 1:], [0, 1]).all()
        and (bad[:, 1:].sum(axis=1) <= 1).all(),
        "mixed failures",
    )
    keys = 100 * models[:, 0] + models[:, 2]
    same(bad[:, 0], np.sort(keys), "failure roster")
    same(bad[:, 1], models[np.argsort(keys), 5], "deployment failures")
    return [f[:, 5].sum(), *bad[:, 1:].sum(axis=0)]


def publish(assessment, base, out):
    flags = failures(
        table(base / "training/fits.tsv", 7),
        table(base / "deploy/models.tsv", 7),
        table(base / "training/match.tsv", 4),
        table(base / "learned/failures.tsv", 4),
    )
    index = table(base / "inputs/index.tsv", 14)
    summaries = []
    pairs = []
    gains = []
    for panel, size, n in [(1, 448, 6), (2, 1080, 10), (3, 432, 6)]:
        raw = _read(assessment / str(panel) / "scores.tsv")
        report, paired, individual = reconcile(raw)
        groups = index[(index[:, 1] == panel) & (index[:, 2] == 3), 3]
        rows = raw[(raw[:, 0] == 0) & (raw[:, 1] == 1) & (raw[:, 2] >= 0)]
        ids, counts = np.unique(groups, return_counts=True)
        same(
            rows[np.argsort(rows[:, 2]), 2:4],
            np.column_stack((ids, counts)),
            "group identity",
        )
        require(
            report[0][3] == size and len(np.unique(raw[:, 2])) == 1 + n, "wrong panel"
        )
        summaries.extend((panel, *r) for r in report)
        pairs.extend((panel, *r) for r in paired)
        gains.extend((panel, *r) for r in individual)
    out.mkdir(exist_ok=False, parents=True)
    tsv(out / "failures.tsv", "fits selected cpu device", [flags])
    tsv(
        out / "average.tsv",
        "panel weight method starts drawings mass total blind best gain room half exact_loss "
        + score._OUTCOMES,
        summaries,
    )
    tsv(
        out / "paired.tsv",
        "panel weight rival delta wins ties losses groups_won groups_tied groups_lost strict_scores",
        pairs,
    )
    tsv(
        out / "groups.tsv",
        "panel weight rival seed group drawings mass JEPA rival_total delta",
        gains,
    )


if __name__ == "__main__":
    cli = argparse.ArgumentParser(description=__doc__)
    cli.add_argument("assessment", type=Path)
    cli.add_argument("output", type=Path)
    cli.add_argument("--base", type=Path, default=BASE / "marks")
    args = cli.parse_args()
    publish(args.assessment, args.base, args.output)
