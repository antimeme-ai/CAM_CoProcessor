"""Score actual paid work and distinguish three kinds of shared decisions."""

from collections import Counter
from dataclasses import dataclass

import numpy as np

from .data import CHARGE, LEAVES, MASKS, MEMBER, PARTS, locate, require, same
from .footprints import components

_MEMBERS = 1 << np.arange(8)
_COUNT = np.array([i.bit_count() for i in range(256)])
_BTRIAL = np.full((256, 8), -1, int)
_SUPPORT, _BODY = np.nonzero(MEMBER)
_BTRIAL[MASKS[_SUPPORT], _BODY] = np.arange(len(_BODY))
_INDEX = _BTRIAL[LEAVES, np.arange(8)]
_SUPPORT_INDEX = locate(MASKS, LEAVES)


class First:
    def __init__(self, bank, ids=None):
        require(bank.menu is not None, "missing first jobs")
        self.menu = m = bank.menu if ids is None else bank.menu.subset(np.asarray(ids))
        self.ids = m.ids
        t = bank.at[np.isin(bank.menu.a[:, 0], self.ids)]
        self.declared = t[:, :, 12] @ _MEMBERS
        self.part = locate(PARTS, m.a[:, 2])
        self.known = (_COUNT[t[:, :, 11]] == 1).sum(axis=1)
        self.starts = bank.openings
        self.costs = bank.effort[
            (bank.effort[:, 1] == 1) & np.isin(bank.effort[:, 0], self.ids), 3:6
        ]

    def control(self, kind):
        ix = np.flatnonzero(self.menu.a[:, 1] == kind)
        same(self.menu.a[ix, 0], self.ids, "absent diagnostic")
        return ix[:, None]

    def openings(self, index):
        goal = self.ids[index]
        s, t = np.searchsorted(self.starts[:, 0], [goal, goal + 1])
        q = self.starts[s:t]
        i = np.r_[0, np.cumsum(q[1:, 1] != q[:-1, 1])]
        out = np.full((i[-1] + 1, len(PARTS)), -1, np.int64)
        out[i, locate(PARTS, q[:, 3])] = q[:, 4]
        return out

    def choose(self, rows):
        p = self.menu.select(rows)
        chosen = np.take_along_axis(self.menu.entry, p, axis=1)
        chosen[:, ~rows.active] = -1
        return chosen


class Second:
    def __init__(self, bank, ids=None):
        self.ids = bank.b_ids if ids is None else np.asarray(ids)
        ix = locate(bank.b_ids, self.ids)
        self.k = bank.k[ix]
        self.loss = bank.loss[ix]
        self.h = self.loss @ CHARGE.T
        traces = bank.bt[ix]
        # Every body takes exactly one B trial for each possible partition on A.
        require(np.all(_INDEX >= 0), "unreachable member lookup")
        self.declared = traces[:, :, 12][:, _INDEX] @ _MEMBERS
        self.totals = np.stack(
            [traces[:, :, j][:, _INDEX].sum(axis=2) for j in (12, 13, 14, 4, 16, 17)],
            axis=2,
        )
        same(self.k[:, None] - self.h, self.totals[:, :, 0], "future declarations")
        require(not traces[:, :, 15].any(), "protected B loss")
        # Work if each individual trial solves from scratch after handoff.
        effort = bank.effort[bank.effort[:, 1] == 2, 3:6].reshape(-1, 21, 3)[ix]
        self.costs = effort[:, _SUPPORT_INDEX].sum(axis=2)


@dataclass
class Physical:
    current: np.ndarray
    later: np.ndarray
    both: np.ndarray
    known: np.ndarray
    cost: np.ndarray

    @property
    def total(self):
        return self.current[:, :, 0] + self.later[:, :, 0]


class Pairs:
    def __init__(self, first, second):
        self.first = first
        self.second = second
        self.b = np.arange(len(second.ids))
        self.shape = (len(first.ids), len(second.ids))
        self.exact = first.menu.values(second.loss) + second.k

    def plans(self, rows):
        return self.first.choose(rows)

    def value(self, rows, b):
        a = self.first
        return a.menu.a[rows, 8] + self.second.k[b] - self.second.h[b, a.part[rows]]

    def check(self, plans):
        a = self.first
        require(
            plans.dtype.kind in "iu"
            and np.all((plans >= 0) & (plans < len(a.menu.a)))
            and plans.shape in (self.shape, (self.shape[0], 1)),
            "invalid policy",
        )
        require(np.all(a.menu.a[plans, 0] == a.ids[:, None]), "changed A identity")
        return np.broadcast_to(plans, self.shape)

    def physical(self, plans):
        a, b = self.first, self.second
        rows = self.check(plans)
        parts = a.part[rows]
        now = a.menu.a[rows, 8:14]
        later = b.totals[self.b, parts]
        together = _COUNT[a.declared[rows] & b.declared[self.b, parts]]
        result = Physical(now, later, together, a.known[rows], b.costs[self.b, parts])
        same(result.total, self.value(plans, self.b), "trial mismatch")
        require(np.all(result.total <= self.exact), "privileged bound exceeded")
        return result

    def edges(self):
        x, y = edges(self.shape[1])
        return strict(self.first.menu.r, self.second.h, x, y, self.first.openings)

    def swapped(self, plans):
        x, y = edges(self.shape[1])
        rows = self.check(plans)
        return (
            self.value(rows[:, x], x)
            + self.value(rows[:, y], y)
            - self.value(rows[:, x], y)
            - self.value(rows[:, y], x)
        )


def _values(r, h):
    require(np.all((r >= 0).any(axis=1)), "empty alternatives")
    return np.where(r[:, None, :] >= 0, r[:, None, :] - h, -(1 << 40))


def optima(r, h):
    """Value and all optimal partitions as one integer set for each pair."""
    require(r.shape[1] <= 62, "too many partition columns")
    score = _values(r, h)
    best = score.max(axis=2)
    return best, (score == best[:, :, None]) @ (1 << np.arange(r.shape[1]))


def conflicts(x, y):
    """A witness row with disjoint optimal sets, or -1 for no such row."""
    out = np.full((x.shape[1], y.shape[1]), -1, int)
    for i, a in enumerate(x.T):
        disjoint = (a[:, None] & y) == 0
        out[i] = np.where(disjoint.any(axis=0), disjoint.argmax(axis=0), -1)
    return out


def can_share(mask):
    return bool(np.all(np.bitwise_and.reduce(mask, axis=1) != 0))


def clique(witness):
    """Largest pairwise-incompatible subset. Each edge has a numerical A witness."""
    n = len(witness)
    graph = [sum(1 << int(j) for j in np.flatnonzero(r >= 0)) for r in witness]
    require(
        np.all(np.diag(witness) < 0) and np.array_equal(witness >= 0, witness.T >= 0),
        "invalid conflict graph",
    )
    best = ()

    def visit(prefix, candidates):
        nonlocal best
        if len(prefix) > len(best):
            best = prefix
        # A greedy coloring bounds how many further choices can coexist.
        order = []
        rest = candidates
        color = 0
        while rest:
            color += 1
            take = rest
            while take:
                bit = take & -take
                j = bit.bit_length() - 1
                order.append((color, j))
                rest ^= bit
                take = (take ^ bit) & ~graph[j]
        for bound, j in reversed(order):
            if len(prefix) + bound <= len(best):
                break
            visit((*prefix, j), candidates & graph[j])
            candidates ^= 1 << j

    visit((), (1 << n) - 1)
    return best


def edges(n):
    require(n > 0 and n % 4 == 0, "whole sibling sets")
    i = np.arange(0, n, 4)[:, None]
    return (i + [0, 0, 1, 2]).ravel(), (i + [1, 2, 3, 3]).ravel()


@dataclass
class Strict:
    tree: np.ndarray
    opening: np.ndarray


def strict(r, h, x, y, per_opening):
    """Free later continuation for a common opening. A common tree fixes both."""
    prices, back = np.unique(h, axis=0, return_inverse=True)
    ix, iy = back[x], back[y]
    v = _values(r, prices).max(axis=2)
    separate = v[:, ix] + v[:, iy]
    sums, pair = np.unique(prices[ix] + prices[iy], axis=0, return_inverse=True)
    common = _values(2 * r, sums).max(axis=2)[:, pair]
    tree = separate - common
    opening = np.empty_like(tree)
    for i in range(len(r)):
        alternatives = per_opening(i)
        same(alternatives.max(axis=0), r[i], "incomplete opening relation")
        best = _values(alternatives, prices).max(axis=2)
        opening[i] = separate[i] - (best[:, ix] + best[:, iy]).max(axis=0)
    require(np.all((opening >= 0) & (tree >= opening)), "strictness bounds")
    return Strict(tree, opening)


@dataclass
class Transfer:
    best: np.ndarray
    first: np.ndarray
    shared: np.ndarray


def _active(s):
    require(s.dtype == np.int64 and s.ndim == 2 and len(s) > 0, "score matrix")
    active = s > np.iinfo(np.int64).min
    require(active[0].any() and np.all(active == active[0]), "inconsistent offer set")
    require(
        np.all((s[active] >= -(1 << 40)) & (s[active] < (1 << 40))),
        "invalid job counts",
    )
    return active[0]


def _assigned(actual, *vectors):
    active = _active(actual)
    for codes in vectors:
        require(
            codes.shape == (len(actual),)
            and codes.dtype.kind in "iu"
            and np.all((0 <= codes) & (codes < len(active)))
            and active[codes].all(),
            "inactive assignment",
        )
    return active


def transfer(fitting, actual):
    """Keep global best and the fit-tie choices fixed for all subgroups."""
    require(fitting.shape == actual.shape, "shifted jobs")
    same(_active(fitting), _active(actual), "changed dictionary")
    ties = fitting == fitting.max(axis=1, keepdims=True)
    return Transfer(
        actual.argmax(axis=1),
        fitting.argmax(axis=1),
        np.where(ties, actual, np.iinfo(np.int64).min).argmax(axis=1),
    )


def decomposition(actual, ref, codes):
    _assigned(actual, codes, ref.best, ref.first, ref.shared)
    i = np.arange(len(codes))
    x = actual[i, ref.best]
    y = actual[i, ref.shared]
    z = actual[i, ref.first]
    return np.column_stack((x - y, y - z, z - actual[i, codes]))


@dataclass
class EdgeScores:
    advantage: np.ndarray
    deficit: np.ndarray
    over_shared: np.ndarray


def edge_scores(actual, x, y, codes):
    # Exclude reserved negative-infinity columns before any pairwise sums.
    active = _assigned(actual, codes)
    require(
        x.shape == y.shape
        and x.ndim == 1
        and all(np.all((0 <= index) & (index < len(codes))) for index in (x, y)),
        "job indices",
    )
    usable = np.where(active, actual, -(1 << 50))
    separate = usable.max(axis=1)
    common = (usable[x] + usable[y]).max(axis=1)
    got = actual[x, codes[x]] + actual[y, codes[y]]
    swapped = actual[x, codes[y]] + actual[y, codes[x]]
    return EdgeScores(got - swapped, separate[x] + separate[y] - common, got - common)


@dataclass
class Novelty:
    new_a: np.ndarray
    new_h: np.ndarray
    new_contrast: np.ndarray
    excluded: np.ndarray
    witness: np.ndarray
    old: np.ndarray


def _new(rows, previous):
    _, ix = np.unique(np.vstack((previous, rows)), axis=0, return_inverse=True)
    return ~np.isin(ix[len(previous) :], ix[: len(previous)])


def novelty(r, h, old_r, old_h):
    """Compare complete profiles and all differences observable on actual menus."""
    prior = np.unique(old_h, axis=0)
    earlier = np.unique(old_r, axis=0)
    menu, first = np.unique(r, axis=0, return_index=True)
    new_h, inv = np.unique(h, axis=0, return_inverse=True)
    _, x = optima(menu, new_h)
    _, y = optima(menu, prior)
    conflict = conflicts(x, y)
    witness = np.where(conflict < 0, -1, first[conflict])[inv]

    def contrasts(cost):
        views = []
        for mask in np.unique(menu >= 0, axis=0):
            view = cost[:, mask]
            views.append(view - view[:, :1])
        return np.hstack(views)

    unseen = _new(contrasts(new_h), contrasts(prior))[inv]
    return Novelty(
        _new(r, earlier),
        _new(h, prior),
        unseen,
        (witness >= 0).all(axis=1),
        witness,
        prior,
    )


def _shape(g, part):
    x, y = part % 25, part // 25

    def transform(a, b):
        return tuple(
            sorted(
                (int(i), int(j), int(g[k, 0]), int(g[k, 1]))
                for i, j, k in zip(a - a.min(), b - b.min(), part, strict=True)
            )
        )

    return min(
        transform(i * a, j * b)
        for a, b in ((x, y), (y, x))
        for i in (-1, 1)
        for j in (-1, 1)
    )


def multiplicities(grids):
    keys = [tuple(sorted(_shape(g, c) for c in components(g))) for g in grids]
    tally = Counter(keys)
    return np.array([tally[k] for k in keys])
