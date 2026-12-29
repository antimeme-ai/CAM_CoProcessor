"""Retrospective bounds and attaining tables for fixed finite populations."""

from dataclasses import dataclass
from functools import lru_cache
from itertools import combinations

import numpy as np

from .data import CHARGE, Bank, Fold, Goals, locate, require, same
from .decisions import can_share, clique, conflicts, optima
from .evaluation import cohorts
from .fit import write
from .prices import Rows, refit


@dataclass
class Grouping:
    clique: tuple
    assign: np.ndarray
    conflicts: np.ndarray


def partition(best):
    """Minimum common-optimum cover. Every column is a B. Every row is an A."""
    require(
        best.ndim == 2
        and best.size > 0
        and best.dtype.kind in "iu"
        and np.all(best > 0),
        "empty optimum set",
    )
    graph = conflicts(best, best)
    seeds = clique(graph)
    assignment = np.full(best.shape[1], -1, int)
    assignment[list(seeds)] = np.arange(len(seeds))
    initial = [best[:, j] for j in seeds]
    rest = tuple(map(int, np.flatnonzero(assignment < 0)))

    def visit(groups, left, limit):
        if not left:
            return True
        # A pairwise compatibility graph alone loses higher-order conflicts.
        # Try the job with the fewest compatible groups first.
        ok = (np.stack(groups)[:, :, None] & best[:, left]).all(axis=1)
        p = int(ok.sum(axis=0).argmin())
        index = left[p]
        new = left[:p] + left[p + 1 :]
        tried = set()
        for k in np.flatnonzero(ok[:, p]):
            token = groups[k].tobytes()
            if token in tried:
                continue
            tried.add(token)
            current = groups.copy()
            current[k] = groups[k] & best[:, index]
            assignment[index] = k
            if visit(current, new, limit):
                return True
        if len(groups) < limit:
            assignment[index] = len(groups)
            if visit([*groups, best[:, index]], new, limit):
                return True
        assignment[index] = -1
        return False

    for size in range(len(seeds), best.shape[1] + 1):
        if visit(initial, rest, size):
            for i in range(size):
                keep = assignment == i
                require(keep.any() and can_share(best[:, keep]), "incompatible group")
            return Grouping(seeds, assignment.copy(), graph)
    raise ValueError("singleton grouping failed")


@dataclass
class Solution:
    rows: Rows
    assign: np.ndarray
    nodes: np.ndarray
    witness: list
    profiles: int


def _check(menu, loss, rows, assign):
    """Apply the published canonical tie rule even when many partitions tie."""
    choices = menu.select(rows)[:, assign]
    a = np.arange(len(menu.ids))[:, None]
    b = np.arange(len(loss))
    totals = menu.r[a, choices] - (loss @ CHARGE.T)[b, choices]
    same(totals, menu.values(loss), "suboptimal cover")


def build(menu, jobs, loss):
    require(len(jobs) == len(loss) and len(np.unique(jobs)) == len(jobs), "job mapping")
    r, ai = np.unique(menu.r, axis=0, return_index=True)
    h, bi, inverse = np.unique(
        loss @ CHARGE.T, axis=0, return_index=True, return_inverse=True
    )
    values, best = optima(r, h)
    q = partition(best)
    code = q.assign[inverse]
    rows = refit(loss, code, int(code.max()) + 1)
    _check(menu, loss, rows, code)
    witness = []
    for x, y in combinations(q.clique, 2):
        i = q.conflicts[x, y]
        use = r[i] >= 0
        common = (2 * r[i] - h[x] - h[y])[use].max()
        separate = values[i, x] + values[i, y]
        require(i >= 0 and separate > common, "missing conflict witness")
        witness.append(
            (
                jobs[bi[x]],
                jobs[bi[y]],
                menu.ids[ai[i]],
                best[i, x],
                best[i, y],
                separate - common,
            )
        )
    return Solution(rows, code, jobs[bi[list(q.clique)]], witness, len(h))


def _cover(cover):
    """Choose a minimum subset of available price rows or return None."""
    jobs, rows = cover.shape
    masks = [sum(1 << int(i) for i in np.flatnonzero(cover[:, j])) for j in range(rows)]
    keep = [
        j
        for j, s in enumerate(masks)
        if s and not any((t != s or k < j) and t & s == s for k, t in enumerate(masks))
    ]
    options = [tuple(j for j in keep if cover[i, j]) for i in range(jobs)]
    if not all(options):
        return None

    @lru_cache(None)
    def search(left):
        if not left:
            return ()
        group = min((v for i, v in enumerate(options) if left >> i & 1), key=len)
        return min(((j, *search(left & ~masks[j])) for j in group), key=len)

    selected = search((1 << jobs) - 1)
    return np.array(selected)[cover[:, selected].argmax(axis=1)]


def pure(menu, loss, old_ids, old_loss):
    """One old goal number per new B, with one common price and tie order."""
    require(len(old_loss) == len(old_ids), "old prices")
    old, extract = np.unique(old_loss, axis=0, return_index=True)
    new, inv = np.unique(loss, axis=0, return_inverse=True)
    chosen = menu.select(Rows.single(old))
    current = np.take_along_axis(menu.r, chosen, axis=1)
    h = new @ CHARGE.T
    best = menu.values(new)
    cover = np.array(
        [
            np.all(current - cost[chosen] == val[:, None], axis=0)
            for cost, val in zip(h, best.T, strict=True)
        ]
    )
    assignments = _cover(cover)
    if assignments is None:
        return None
    _check(menu, loss, Rows.single(old), assignments[inv])
    return old_ids[extract[assignments[inv]]]


def analyze(base, output):
    output.mkdir()
    g = Goals(base)
    f = Bank(base, g, Fold.FIT)
    earlier = Bank(base, g, Fold.EARLIER)
    a = Bank(base, g, Fold.COMPARE)
    low = Bank(base, g, Fold.LOWERED)
    u = Bank(base, g, Fold.UNIFORM)
    cases = cohorts(g)
    jobs = np.r_[a.b_ids, u.b_ids]
    cases[6] = a.menu.ids, jobs
    losses = np.vstack([a.loss, u.loss])
    stats = []
    for c, (current, next_jobs) in cases.items():
        m = (low if c == 3 else a).menu.subset(current)
        loss = losses[locate(jobs, next_jobs)]
        result = build(m, next_jobs, loss)
        folder = output / str(c)
        folder.mkdir()
        counts = []
        source = []
        for bank in (earlier, f):
            ids = pure(m, loss, bank.b_ids, bank.loss)
            counts.append(-1 if ids is None else len(np.unique(ids)))
            source.append(np.full(len(loss), -1) if ids is None else ids)
        stats.append(
            (
                c,
                len(current),
                len(next_jobs),
                result.profiles,
                len(result.nodes),
                len(result.rows.n),
                *counts,
            )
        )
        write(
            folder / "prices.tsv",
            "code n joint L12 L17 L34 L68 L102 L136 L192 L196 L204 L238 L255",
            (
                (k, n, *s)
                for k, (n, s) in enumerate(
                    zip(result.rows.n, result.rows.h, strict=True)
                )
            ),
        )
        write(
            folder / "assignment.tsv",
            "goal code earlier fitting",
            zip(next_jobs, result.assign, *source, strict=True),
        )
        write(
            folder / "witness.tsv",
            "left right a optimal_left optimal_right deficit",
            result.witness,
        )
        write(folder / "nodes.tsv", "goal", ((n,) for n in result.nodes))
    write(
        output / "sizes.tsv",
        "cohort a b profiles clique messages earlier fitting",
        stats,
    )
