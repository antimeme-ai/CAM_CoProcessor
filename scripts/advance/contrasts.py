"""Take paired differences. All promotion decisions use integers or fractions."""

import csv
from collections import Counter
from dataclasses import dataclass
from fractions import Fraction

from .data import require
from .fit import SEEDS, write
from .forecast import MODELS
from .network import Arm
from .score import parent_mean

# Only policies with the same or less advance information. Include the
# fitting-only and message-free controls. Do not rank against hindsight here.
COMPARATORS = (
    1,
    2,
    3,
    4,
    9,
    10,
    11,
    12,
    13,
    *(100 * int(k) for k in Arm if k != Arm.JOINT),
)


def members(cohort):
    out = {i: (i,) * 5 for i in range(1, 18) if i != 3 or cohort != 3}
    for base in [*(100 * int(k) for k in Arm), 2200]:
        out[base] = tuple(base + s for s in SEEDS)
    return out


@dataclass
class Outcome:
    total: int | Fraction
    b: tuple
    tree: Fraction | None
    opening: Fraction | None
    joint: Fraction | None
    assignment: Fraction | None
    reweighted: float


def _read(path):
    with path.open() as f:
        yield from csv.DictReader(f, delimiter="\t")


def _rate(rows, key, good, summary, count, hits, metric):
    n = [int(r[key]) for r in rows]
    d = [int(r[good]) for r in rows]
    require(
        sum(n) == int(summary[count]) and sum(d) == int(summary[hits]),
        "inconsistent parent totals",
    )
    require(
        sum(v > 0 for v in n) == int(summary[key.split("_")[0] + "_parents"]),
        "eligible parent count",
    )
    mean = parent_mean(d, n)
    require(
        float(summary[metric]) == (-1 if mean is None else float(mean)), "parent mean"
    )
    return mean


def _eligible(rows, size):
    counts = []
    for r in rows:
        t, o, j = int(r["tree"]), int(r["opening"]), int(r["joint_cases"])
        h, g, v = int(r["hits"]), int(r["hits_opening"]), int(r["joint_total"])
        require(
            0 <= o <= t <= size and 0 <= g <= h <= t and 0 <= o - g <= t - h,
            "invalid strict outcomes",
        )
        require(0 <= j <= size and 0 <= v <= 16 * j, "joint profile counts")
        win, loss, margin = int(r["wins"]), int(r["losses"]), int(r["advantage"])
        # Both A totals cancel on exchange. Each of the two remaining
        # B differences is in [-8, 8].
        require(
            win >= 0
            and loss >= 0
            and win + loss <= size
            and win - 16 * loss <= margin <= 16 * win - loss,
            "swap counts",
        )
        counts.append((t, o, j))
    return counts


def load(path, pop):
    """Check all independent sums and recover the exact eligible fractions."""
    p = pop.study.pairs
    m = members(pop.cohort)
    keys = {i for ids in m.values() for i in ids}
    families = sorted(set(map(int, pop.b[:, 2])))
    require(families == [6, 7, 8], "B families")
    family = {i: [0] * 3 for i in keys}
    parents = {i: [] for i in keys}
    na = Counter(pop.a[:, 2])
    nb = Counter(map(tuple, pop.b[:, 2:4]))
    covered = set()
    for r in _read(path / "groups.tsv"):
        i = int(r["method"])
        key = (i, int(r["a"]), int(r["b"]), int(r["topology"]))
        require(i in keys and key not in covered, "duplicate group")
        cases = na[key[1]] * nb[key[2:]]
        require(
            int(r["pairs"]) == cases and 0 <= int(r["total"]) <= 16 * cases,
            "incorrect group size",
        )
        covered.add(key)
        family[i][families.index(key[2])] += int(r["total"])
    grain = {(a, b, t) for a in na for b, t in nb}
    require(
        covered == {(i, *item) for i in keys for item in grain}, "incomplete groups"
    )
    for r in _read(path / "parents.tsv"):
        require(int(r["method"]) in keys, "parent policy")
        parents[int(r["method"])].append(r)
    eligible = None
    scores = {}
    for s in _read(path / "summary.tsv"):
        i = int(s["method"])
        require(i in keys and i not in scores, "duplicate summary")
        cases = p.shape[0] * p.shape[1]
        require(int(s["pairs"]) == cases, "incorrect denominator")
        tree = op = joint = assignment = None
        rows = parents[i]
        if pop.cohort <= 3:
            require(
                [int(r["parent"]) for r in rows] == p.second.ids[::4].tolist(),
                "parent order",
            )
            counts = _eligible(rows, 4 * p.shape[0])
            require(eligible is None or eligible == counts, "different eligible cases")
            eligible = counts
            tree = _rate(
                rows, "tree", "hits", s, "tree_strict", "tree_hits", "tree_rate"
            )
            op = _rate(
                rows,
                "opening",
                "hits_opening",
                s,
                "opening_strict",
                "opening_hits",
                "opening_rate",
            )
            joint = _rate(
                rows,
                "joint_cases",
                "joint_total",
                s,
                "joint_cases",
                "joint_total",
                "joint_mean",
            )
            assignment = Fraction(sum(int(r["advantage"]) for r in rows), 2 * cases)
            require(float(assignment) == float(s["assignment"]), "assignment effect")
        else:
            require(not rows, "unexpected uniform parent")
        scores[i] = Outcome(
            int(s["total"]),
            tuple(family[i]),
            tree,
            op,
            joint,
            assignment,
            float(s["reweighted"]),
        )
    return scores


def _mean(values):
    return sum(values, Fraction()) / len(values) if values[0] is not None else None


def _average(rows):
    return Outcome(
        _mean([r.total for r in rows]),
        tuple(_mean(v) for v in zip(*(r.b for r in rows), strict=True)),
        *(
            _mean(list(v))
            for v in zip(
                *[(r.tree, r.opening, r.joint, r.assignment) for r in rows], strict=True
            )
        ),
        sum(r.reweighted for r in rows) / len(rows),
    )


def _difference(x, y):
    return Outcome(
        x.total - y.total,
        tuple(a - b for a, b in zip(x.b, y.b, strict=True)),
        *(
            None if a is None else a - b
            for a, b in zip(
                (x.tree, x.opening, x.joint, x.assignment),
                (y.tree, y.opening, y.joint, y.assignment),
                strict=True,
            )
        ),
        x.reweighted - y.reweighted,
    )


@dataclass
class Contrast:
    mean: Outcome
    delta: Outcome
    differences: tuple
    leave: tuple
    seed_wins: int
    family_wins: int
    recovery: Fraction | None
    useful: int
    failed: int


def contrasts(groups, scores, failures):
    """Each deterministic method occurs in all five pairs."""
    require(
        {i for g in groups.values() for i in g} == scores.keys(),
        "missing or extra assessment",
    )
    require(
        len(
            {
                tuple(z is None for z in (q.tree, q.opening, q.joint, q.assignment))
                for q in scores.values()
            }
        )
        == 1,
        "unequal support",
    )
    require(
        all(sum(q.b) == q.total and len(q.b) == 3 for q in scores.values()),
        "strata differ from all pairs",
    )
    require(all(i in MODELS and i in scores for i in failures), "missing failed fit")
    ref = scores[5].total
    head = scores[8].total - ref
    average = {k: _average([scores[j] for j in v]) for k, v in groups.items()}
    result = {}
    for key, ids in groups.items():
        differences = tuple(
            scores[a].total - scores[b].total
            for a, b in zip(groups[300], ids, strict=True)
        )
        leave = tuple(
            Fraction(sum(differences) - v, len(differences) - 1) for v in differences
        )
        value = average[key]
        delta = _difference(average[300], value)
        failed = sum((j - 2000 if j > 2000 else j) in failures for j in set(ids))
        recovery = (value.total - ref) / head if head > 0 else None
        useful = (
            -1 if recovery is None else int(recovery >= Fraction(1, 2) and failed == 0)
        )
        result[key] = Contrast(
            value,
            delta,
            differences,
            leave,
            sum(n > 0 for n in differences),
            sum(n > 0 for n in delta.b),
            recovery,
            useful,
            failed,
        )
    return result


def overlap(report):
    """Distinguish wins against each baseline from wins against both at once."""
    direct, raw = report[100], report[400]
    return (
        sum(
            min(a, b) > 0
            for a, b in zip(direct.differences, raw.differences, strict=True)
        ),
        sum(min(a, b) > 0 for a, b in zip(direct.delta.b, raw.delta.b, strict=True)),
    )


def assess(report):
    """Apply the predeclared comparison criteria. Empty required slices are open."""
    joint = report[300]
    yield 1, 300, int(not joint.failed)
    yield 2, 300, joint.useful
    yield (
        3,
        300,
        (-1 if joint.mean.assignment is None else int(joint.mean.assignment > 0)),
    )
    for k in COMPARATORS:
        row = report[k]
        yield 4, k, (-1 if row.failed else int(row.delta.total > 0))
    for k in (100, 400):
        row = report[k]
        d = row.delta
        for test, diff in ((5, d.tree), (6, d.opening), (7, d.joint)):
            yield test, k, (-1 if row.failed or diff is None else int(diff > 0))
        yield 8, k, (-1 if row.failed else int(row.seed_wins >= 4))
        yield 9, k, (-1 if row.failed else int(row.family_wins >= 2))


def _n(v):
    return "NA" if v is None else float(v)


def _values(q):
    return tuple(
        map(_n, (q.total, *q.b, q.tree, q.opening, q.joint, q.assignment, q.reweighted))
    )


def compare(path, pop, failures):
    result = contrasts(members(pop.cohort), load(path, pop), failures)
    write(
        path / "contrasts.tsv",
        "method total b6 b7 b8 tree opening joint assignment reweighted "
        "d_total d_b6 d_b7 d_b8 d_tree d_opening d_joint d_assignment d_reweighted "
        "d11 d23 d37 d53 d71 omit11 omit23 omit37 omit53 omit71 wins families fraction half failed",
        (
            (
                k,
                *_values(c.mean),
                *_values(c.delta),
                *c.differences,
                *map(float, c.leave),
                c.seed_wins,
                c.family_wins,
                _n(c.recovery),
                c.useful,
                c.failed,
            )
            for k, c in result.items()
        ),
    )
    if pop.cohort == 1:
        write(path / "overlap.tsv", "seeds families", [overlap(result)])
        write(path / "gates.tsv", "criterion method passed", assess(result))
