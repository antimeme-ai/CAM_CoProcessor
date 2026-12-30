"""Measure the decisions required by single-axis edits to an unseen drawing."""

from dataclasses import dataclass
from fractions import Fraction
from itertools import combinations
from pathlib import Path

import numpy as np

from scripts.advance.data import locate, require, same
from scripts.advance.decisions import strict

from .grids import compile_grid
from .material import tsv
from .value import ACTIVE, fit_rows, key


@dataclass(frozen=True)
class Edges:
    panel: int
    ids: np.ndarray
    parents: np.ndarray
    groups: np.ndarray
    x: np.ndarray
    y: np.ndarray
    axis: np.ndarray
    lo: np.ndarray
    hi: np.ndarray
    equal: np.ndarray


def edges(batch):
    """Within each family enumerate every pair changing one coordinate."""
    ids = batch.ids
    require(
        len(ids) > 0
        and ids.dtype.kind in "iu"
        and np.all(ids > 0)
        and np.all(ids[1:] > ids[:-1])
        and (batch.fold == 3).all()
        and batch.panel[0] in (1, 2)
        and (batch.panel == batch.panel[0]).all(),
        "one ordered comparison panel",
    )
    panel = int(batch.panel[0])
    sizes = (2, 2) if panel == 1 else (3, 2, 3)
    width = int(np.prod(sizes))
    require(len(ids) % width == 0, "incomplete family")
    parents = ids[::width]
    groups = batch.group[::width]
    same(ids.reshape(-1, width), parents[:, None] + np.arange(width), "sibling order")
    same(batch.parent, np.repeat(parents, width), "family identity")
    same(batch.group, np.repeat(groups, width), "split family")
    require((groups > 0).all(), "reserved aggregate group")
    c = compile_grid(batch.grid)
    same(c.needs, np.repeat(c.needs[::width], width, axis=0), "changing demand")
    k = key(c)
    positions = np.arange(width).reshape(sizes)
    local = []
    for axis, levels in enumerate(sizes):
        for lo, hi in combinations(range(levels), 2):
            x, y = (
                np.take(positions, [lo, hi], axis=axis).swapaxes(0, axis).reshape(2, -1)
            )
            local.extend((a, b, axis + 1, lo, hi) for a, b in zip(x, y, strict=True))
    x, y, axis, lo, hi = np.tile(np.array(local), (len(parents), 1)).T
    start = np.repeat(np.arange(0, len(ids), width), len(local))
    x = x + start
    y = y + start
    return Edges(
        panel, ids, parents, groups, x, y, axis, lo, hi, (k[x] == k[y]).all(axis=1)
    )


@dataclass(frozen=True)
class Bounds:
    """Tree and opening losses by A and edge. Price losses already sum over As."""

    tree: np.ndarray
    opening: np.ndarray
    exact: np.ndarray
    common: np.ndarray
    code: np.ndarray
    winners: np.ndarray
    j: np.ndarray
    regret: np.ndarray
    changes: np.ndarray
    first: np.ndarray


def _winners(scores):
    """Mask over actual code numbers, preserving every tied maximum."""
    return (scores == scores.max(axis=1, keepdims=True)) @ (1 << ACTIVE)


def bounds(pairs, choices, j, x, y):
    """Compute each restriction once. x and y index the second-job rows."""
    a, n = pairs.shape
    require(
        a > 0
        and n > 0
        and choices.shape == (a, len(ACTIVE))
        and choices.dtype.kind in "iu"
        and j.shape == (n, len(ACTIVE))
        and j.dtype.kind in "iu"
        and np.all((0 <= j) & (j <= 16 * a))
        and pairs.exact.shape == (a, n)
        and np.all((0 <= pairs.exact) & (pairs.exact <= 16)),
        "plan or score table",
    )
    require(
        x.ndim == 1
        and x.shape == y.shape
        and len(x) > 0
        and x.dtype.kind in "iu"
        and y.dtype.kind in "iu"
        and np.all((x >= 0) & (x < y) & (y < n)),
        "edge indices",
    )
    j = j.astype(np.int64)
    regret = np.empty((n, len(ACTIVE), a), np.int8)
    for k in range(len(ACTIVE)):
        selected = pairs.check(choices[:, k : k + 1])
        v = pairs.value(selected, pairs.b)
        require(np.all((0 <= v) & (v <= pairs.exact)), "issued tree above optimum")
        same(v.sum(axis=0), j[:, k], "price totals differ from actual trees")
        regret[:, k] = (pairs.exact - v).T

    # Limit the size of the temporary [first jobs, paired prices, partitions]
    # arrays even if very few edges have identical sums.
    tree = np.empty((a, len(x)), np.int64)
    opening = np.empty_like(tree)
    first = pairs.first
    h = pairs.second.h.astype(np.int64)
    for i in range(0, a, 32):
        sl = slice(i, i + 32)
        r = first.menu.r[sl]
        best = np.where(r[:, None, :] >= 0, r[:, None, :] - h, -100).max(axis=2)
        same(best + pairs.second.k, pairs.exact[sl], "stale unrestricted optimum")
        loss = strict(r, h, x, y, lambda row, start=i: first.openings(start + row))
        tree[sl] = loss.tree
        opening[sl] = loss.opening

    exact = pairs.exact.sum(axis=0, dtype=np.int64)
    separate = j.max(axis=1)
    joint = j[x] + j[y]
    common = joint.max(axis=1)
    commands = first.menu.a[choices, 3]
    changes = choices.T[:, None, :] != choices.T[None, :, :]
    starts = commands.T[:, None, :] != commands.T[None, :, :]
    return Bounds(
        tree,
        opening,
        exact[x] + exact[y],
        common,
        separate[x] + separate[y] - common,
        _winners(joint),
        j,
        regret,
        changes,
        starts,
    )


def _eligible(loss):
    # Reuse the same contiguous masks and denominators for every method.
    affected = np.ascontiguousarray(loss.T > 0)
    return affected, affected.sum(axis=1)


def _pair_counts(change, eligibility, both):
    """Count eligible and recovered contexts, then fully recovered edges."""
    strictly, n = eligibility
    good = strictly & both
    require(not (good & ~change).any(), "unchanged decision on a strict recovery")
    hits = good.sum(axis=1)
    return n, hits, n > 0, (n > 0) & (n == hits)


_COUNTS = (
    "edges cases same_key changed tree_changes opening_changes later_changes both "
    "tree tree_hits tree_edges tree_all opening opening_hits opening_edges opening_all "
    "code code_hits code_both earned over_common wins losses swap swap_wins swap_losses"
)


def _moves(e, b, columns, strict_tree, strict_opening, strict_code):
    """One row per edge. A signed advantage always favors the issued assignment."""
    x, y = e.x, e.y
    i, j = columns[x], columns[y]
    d = b.regret
    loss = d[x, i] + d[y, j]
    both = loss == 0
    swap = d[x, j] + d[y, i] - loss
    changed = b.changes[i, j]
    starts = b.first[i, j]
    tree = _pair_counts(changed, strict_tree, both)
    opening = _pair_counts(starts, strict_opening, both)
    got = b.j[x, i] + b.j[y, j]
    over = got - b.common
    won = over == b.code
    same(got, b.exact - loss.sum(axis=1), "edge score totals")
    return np.column_stack(
        (
            np.ones(len(x), int),
            np.full(len(x), loss.shape[1]),
            e.equal,
            i != j,
            changed.sum(axis=1),
            starts.sum(axis=1),
            (changed & ~starts).sum(axis=1),
            both.sum(axis=1),
            *tree,
            *opening,
            strict_code,
            strict_code & won,
            won,
            got,
            over,
            over > 0,
            over < 0,
            swap.sum(axis=1),
            (swap > 0).sum(axis=1),
            (swap < 0).sum(axis=1),
        )
    )


def _rates(counts):
    """Average the within-family fractions equally. -1 denotes no eligible family."""
    for restriction in ("tree", "opening"):
        k = _COUNTS.split().index(restriction)
        rates = [Fraction(int(h), int(n)) for n, h in counts[:, k : k + 2] if n]
        yield len(rates)
        yield float(sum(rates) / len(rates)) if rates else -1


def _emit(e, b, labels, predictions, output):
    require(
        labels.ndim == 1
        and len(labels) > 0
        and labels.dtype.kind in "iu"
        and (labels > 0).all()
        and len(np.unique(labels)) == len(labels)
        and predictions.shape == (len(labels), len(e.ids))
        and predictions.dtype.kind in "iu",
        "method and prediction table",
    )
    columns = locate(ACTIVE, predictions)
    output = Path(output)
    output.mkdir(parents=True, exist_ok=False)
    m = len(e.parents)
    tree, opening, code = _eligible(b.tree), _eligible(b.opening), b.code > 0
    owner = np.repeat(np.arange(m), len(e.x) // m)
    tsv(
        output / "edges.tsv",
        "panel group parent left right axis lo hi same_key cases exact tree tree_loss opening opening_loss best common code winners",
        zip(
            np.full(len(e.x), e.panel),
            e.groups[owner],
            e.parents[owner],
            e.ids[e.x],
            e.ids[e.y],
            e.axis,
            e.lo,
            e.hi,
            e.equal,
            np.full(len(e.x), len(b.tree)),
            b.exact,
            tree[1],
            b.tree.sum(axis=0),
            opening[1],
            b.opening.sum(axis=0),
            b.common + b.code,
            b.common,
            b.code,
            b.winners,
            strict=True,
        ),
    )
    family = b.j.reshape(m, -1, len(ACTIVE))
    scores = family.sum(axis=1)
    best = family.max(axis=2).sum(axis=1)
    common = scores.max(axis=1)
    winners = _winners(scores)
    weak = best == common
    summary = []
    parents = []
    edits = []
    patterns = np.column_stack((e.axis, e.lo, e.hi, e.equal))
    strata = [(r, (patterns == r).all(axis=1)) for r in np.unique(patterns, axis=0)]
    for method, sent in zip(labels, columns, strict=True):
        moves = _moves(e, b, sent, tree, opening, code)
        counts = moves.reshape(m, -1, len(_COUNTS.split())).sum(axis=1)
        got = b.j[np.arange(len(sent)), sent].reshape(m, -1).sum(axis=1)
        weak_hits = weak & (got == best)
        for i, parent in enumerate(e.parents):
            parents.append(
                (
                    e.panel,
                    method,
                    e.groups[i],
                    parent,
                    *counts[i],
                    best[i],
                    common[i],
                    winners[i],
                    got[i],
                    weak[i],
                    weak_hits[i],
                )
            )
        for group in [0, *np.unique(e.groups)]:
            use = (e.groups == group) if group else np.ones(m, bool)
            q = counts[use]
            summary.append(
                (
                    e.panel,
                    method,
                    group,
                    len(q),
                    *q.sum(axis=0),
                    *_rates(q),
                    best[use].sum(),
                    common[use].sum(),
                    got[use].sum(),
                    weak[use].sum(),
                    weak_hits[use].sum(),
                    (best - got)[use & weak].sum(),
                )
            )
        for pattern, mask in strata:
            q = moves[mask]
            edits.append((e.panel, method, *pattern, *q.sum(axis=0)))
    tsv(
        output / "families.tsv",
        f"panel method group parent {_COUNTS} best common winners actual weak weak_hits",
        parents,
    )
    tsv(
        output / "summary.tsv",
        f"panel method group families {_COUNTS} tree_families tree_rate opening_families opening_rate "
        "best common actual weak weak_hits weak_regret",
        summary,
    )
    tsv(output / "edits.tsv", f"panel method axis lo hi equal {_COUNTS}", edits)


def report(batch, pairs, choices, j, labels, predictions, output):
    """Score one full comparison panel. Predictions contain actual issued codes."""
    e = edges(batch)
    n, m, groups, num, axis, equal = {
        1: (448, 112, 6, 448, 2, 88),
        2: (1080, 60, 10, 2700, 1, 36),
    }[e.panel]
    require(
        pairs.shape == (576, n)
        and len(e.parents) == m
        and len(np.unique(e.groups)) == groups
        and len(e.x) == num
        and e.equal.sum() == equal
        and (e.axis[e.equal] == axis).all(),
        "incomplete comparison",
    )
    same(pairs.second.ids, e.ids, "changed B order")
    same(choices, pairs.first.choose(fit_rows())[:, ACTIVE], "wrong price order")
    _emit(e, bounds(pairs, choices, j, e.x, e.y), labels, predictions, output)
