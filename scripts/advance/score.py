"""Evaluate a single committed forecast for each B over every applicable A."""

from dataclasses import dataclass
from fractions import Fraction
from itertools import combinations
from pathlib import Path

import numpy as np

from .data import MASKS, SIZE, require, same
from .decisions import (
    clique,
    conflicts,
    decomposition,
    edge_scores,
    edges,
    multiplicities,
    optima,
    transfer,
)
from .fit import write
from .forecast import BANDS, GEOMETRY, MODELS, PUBLISHED_RULE, WIDER
from .prices import PUBLISHED, Projection, Rows


@dataclass
class Policy:
    id: int
    plans: np.ndarray
    codes: np.ndarray | None = None
    shared: bool = False


def _totals(pairs, rows):
    s = pairs.second
    values = Projection(pairs.first.menu, rows).scores(s.loss)
    values[:, rows.active] += len(pairs.first.ids) * s.k[:, None]
    return values


def _wide(p, f):
    """Reuse identical rational requests, preserving all actual A ties."""
    offers, ix = np.unique(np.column_stack((f.n, f.h)), axis=0, return_inverse=True)
    return p.plans(Rows(offers[:, 0], offers[:, 1:]))[:, ix]


class Study:
    def __init__(self, pairs, bundle, forecast, hybrid):
        self.pairs = pairs
        self.book = bundle
        self.forecast = forecast
        self.hybrid = hybrid
        self.actual = _totals(pairs, bundle.rows)
        self.training = bundle.c - pairs.second.loss @ bundle.u.T
        self.training[:, ~bundle.rows.active] = np.iinfo(np.int64).min
        self.ref = transfer(self.training, self.actual)
        self.best_seven = _totals(pairs, bundle.seven).argmax(axis=1)
        self.shared = pairs.plans(bundle.rows)

    def common(self, k, code):
        require(
            code.shape == (self.pairs.shape[1],)
            and code.dtype.kind in "iu"
            and np.all((code >= 0) & (code < 8))
            and self.book.rows.active[code].all(),
            "invalid predictor",
        )
        return Policy(k, self.shared[:, code], code, True)

    def policies(self):
        p = self.pairs
        q = self.forecast
        yield Policy(1, p.first.control(1))
        yield Policy(2, p.first.control(2))
        if (p.first.menu.a[:, 1] == 3).any():
            yield Policy(3, p.first.control(3))
        yield Policy(4, p.plans(Rows.mean(self.book.loss)))
        yield Policy(5, p.plans(Rows.mean(p.second.loss)))
        yield Policy(6, _wide(p, Rows.single(p.second.loss)))
        yield Policy(7, p.plans(self.book.seven)[:, self.best_seven], self.best_seven)
        yield self.common(8, self.ref.best)
        rules = q.code(PUBLISHED_RULE)
        yield Policy(9, p.plans(PUBLISHED)[:, rules], rules)
        yield Policy(10, p.plans(self.book.refitted)[:, rules], rules)
        for k in (BANDS, GEOMETRY):
            yield self.common(k, q.code(k))
        yield self.common(13, self.hybrid.codes)
        yield self.common(14, self.ref.first)
        for k, f in enumerate((q.wide[BANDS], q.wide[GEOMETRY], self.hybrid.wide), 15):
            yield Policy(k, _wide(p, f))
        for k in MODELS:
            yield self.common(k, q.code(k))
        for k in WIDER[2:]:
            yield Policy(2000 + k, _wide(p, q.wide[k]))


class Population:
    """One of main, matched ordinary, lowered, uniform fifteen or sixteen."""

    def __init__(self, goals, study, cohort):
        self.study = study
        self.cohort = cohort
        p = study.pairs
        self.a = goals.meta(p.first.ids)
        self.b = goals.meta(p.second.ids)
        for rows in (self.a, self.b):
            require(np.all(np.diff(rows[:, 0]) > 0), "duplicate or unordered jobs")
        if cohort <= 3:
            require(len(self.b) % 4 == 0, "whole quartets")
            same(self.b[:, 7], np.tile(np.arange(4), len(self.b) // 4), "variant order")
            same(self.b[:, 8], np.repeat(self.b[::4, 0], 4), "mixed parents")
            same(self.b[:, 0], self.b[:, 8] + self.b[:, 7], "noncontiguous siblings")
        ac = multiplicities(goals.bands(p.first.ids))
        bc = multiplicities(goals.bands(p.second.ids))
        self.mass = 1 / (ac[:, None] * bc)


def slices(data):
    groups = []
    for a in np.unique(data.a[:, 2]):
        for family, topology in np.unique(data.b[:, 2:4], axis=0):
            which = (
                (data.a[:, 2, None] == a)
                & (data.b[:, 2] == family)
                & (data.b[:, 3] == topology)
            )
            groups.append((a, family, topology, which))
    return groups


@dataclass
class Count:
    total: int
    current: np.ndarray
    later: np.ndarray
    both: int
    known: int
    cost: np.ndarray


def tally(p, r, mask):
    require(mask.shape == p.shape and mask.dtype == bool, "invalid subgroup")
    a, b = np.nonzero(mask)
    now = r.current[a, b].sum(axis=0)
    later = r.later[a, b].sum(axis=0)
    return Count(
        int(now[0] + later[0]),
        now,
        later,
        int(r.both[a, b].sum()),
        int(r.known[a, b].sum()),
        r.cost[a, b].sum(axis=0),
    )


def parent_mean(hits, eligible):
    """Keep exact rational comparisons. Returns None on an empty slice."""
    totals = {}
    count = 0
    for hit, cases in zip(hits, eligible, strict=True):
        if cases:
            d = int(cases)
            totals[d] = totals.get(d, 0) + int(hit)
            count += 1
    if not count:
        return None
    return sum(Fraction(n, d) for d, n in totals.items()) / count


def equal_parent(values, include):
    """The number of eligible As or edges varies by parent."""
    require(
        values.shape == include.shape
        and values.dtype.kind in "bui"
        and include.dtype == bool
        and values.shape[1] % 4 == 0,
        "invalid parent statistic",
    )
    eligible = include.reshape(len(include), -1, 4).sum(axis=(0, 2))
    hits = np.where(include, values, 0).reshape(len(include), -1, 4).sum(axis=(0, 2))
    valid = eligible > 0
    return (
        int(valid.sum()),
        float(parent_mean(hits, eligible)) if valid.any() else -1.0,
    )


@dataclass
class Move:
    swap: np.ndarray
    caught: np.ndarray
    over: np.ndarray
    deficit: np.ndarray
    shared: np.ndarray


def movement(study, policy, d, metrics):
    p = study.pairs
    x, y = edges(p.shape[1])
    swap = p.swapped(policy.plans)
    actual = study.actual
    caught = (p.exact == d)[:, x] & (p.exact == d)[:, y]
    safe = np.where(study.book.rows.active, actual, -(1 << 50))
    separate = safe.max(axis=1)
    common = (safe[x] + safe[y]).max(axis=1)
    over = d.sum(axis=0)[x] + d.sum(axis=0)[y] - common
    deficit = separate[x] + separate[y] - common
    if policy.shared:
        direct = edge_scores(actual, x, y, policy.codes)
        same(swap.sum(axis=0), direct.advantage, "edge swap")
        same(over, direct.over_shared, "edge shared code")
        same(deficit, direct.deficit, "edge code deficit")
    rows = np.broadcast_to(policy.plans, p.shape)
    same_tree = rows[:, x] == rows[:, y]
    current = p.first.menu.a
    same_open = current[rows[:, x], 3] == current[rows[:, y], 3]
    require(
        not (caught & same_tree & (metrics.tree > 0)).any(),
        "common optimal plan on strict edge",
    )
    require(
        not (caught & same_open & (metrics.opening > 0)).any(),
        "common first request on strict edge",
    )
    return Move(swap, caught, over, deficit, same_tree)


@dataclass
class Bound:
    nodes: np.ndarray
    witness: list
    distinct: int
    graph: np.ndarray


def share_bounds(p):
    """Pairwise conflict certificate over unique R and H."""
    r, ai = np.unique(p.first.menu.r, axis=0, return_index=True)
    h, bi = np.unique(p.second.h, axis=0, return_index=True)
    _, best = optima(r, h)
    graph = conflicts(best, best)
    indices = clique(graph)
    nodes = p.second.ids[bi[list(indices)]]
    witness = [
        (p.second.ids[bi[x]], p.second.ids[bi[y]], p.first.ids[ai[graph[x, y]]])
        for x, y in combinations(indices, 2)
    ]
    require(
        all(graph[x, y] >= 0 for x, y in combinations(indices, 2)),
        "missing incompatibility",
    )
    return Bound(nodes, witness, len(h), graph)


def exercise(goals, bank_a, bank_b, population, hybrid):
    """Fixed populations, challenge controls and independent disconnected solves."""
    cohort = population.cohort
    pairs = population.study.pairs
    expected = [(576, 1152), (96, 1152), (96, 1152), (576, 12), (576, 12)]
    require(pairs.shape == expected[cohort - 1], "cohort size")
    a, b = population.a, population.b
    same(pairs.first.ids, a[:, 0], "A ids")
    same(pairs.second.ids, b[:, 0], "B ids")
    require(
        np.all(a[:, 1] == (4 if cohort == 3 else 3)) and np.all(a[:, 3] == 1),
        "A population",
    )
    require(np.all(b[:, 1] == (5 if cohort > 3 else 3)), "B population")
    if cohort == 1:
        require(population.mass.sum() == 564 * 1122, "work class multiplicities")
    if cohort in (2, 3):
        require(np.all(a[:, 4] == 3), "witness match")
    identified = pairs.first.menu.r[:, -1] >= 0
    require(np.all(identified == (cohort != 3)), "full identification")
    same(
        bank_a.menu.ids[np.searchsorted(bank_a.menu.ids, a[:, 0])], a[:, 0], "unknown A"
    )
    ix = np.searchsorted(bank_b.b_ids, b[:, 0])
    same(bank_b.b_ids[ix], b[:, 0], "unknown B")
    two = b[:, 3] == 2
    d = bank_b.d[ix]
    same(hybrid.d[two], d[two], "explicit versus full")
    if cohort != 5:
        same(
            pairs.second.loss[:, 2], pairs.second.loss[:, 3], "strong loss equivalence"
        )
    if cohort in (4, 5):
        require(np.all(b[:, 4] == cohort + 11), "uniform depth")
        allowed = np.array([1, cohort == 4, 0, 0] * 2)
        same(d[:, SIZE == 1], np.tile(allowed, (len(d), 1)), "uniform singletons")
        for j, m in enumerate(MASKS):
            if m < 16 or m % 16 == 0:
                known = sum(allowed[t] for t in range(8) if m >> t & 1)
                require(
                    np.all(d[:, j] == known),
                    "fixed-width loss on an admissible support",
                )
    # Moving the two complete components into each other's positions is
    # only a claim about this population, where all contacts fit either box.
    jobs = b[two, 0]
    grids = goals.bands(jobs).reshape(-1, 9, 25, 2)
    positions = {v.tobytes(): i for i, v in enumerate(grids)}
    copy = grids.copy()
    copy[:, :, 9:16] = grids[:, :, 17:24]
    copy[:, :, 17:24] = grids[:, :, 9:16]
    solutions = d[two]
    for i, swapped in enumerate(copy):
        j = positions.get(swapped.tobytes())
        if j is not None:
            same(solutions[i], solutions[j], "different registration after exchange")


def _hit_counts(strict, caught, mask):
    use = (strict > 0) & mask
    hits = caught & use
    eligible, fraction = equal_parent(caught, use)
    whole = use.any(axis=0)
    all_ok = (~use | caught).all(axis=0)
    return (
        use.sum(),
        hits.sum(),
        eligible,
        fraction,
        whole.sum(),
        (whole & all_ok).sum(),
    )


def _metrics(moves, limits, include):
    if moves is None:
        return (-1,) * 17
    x, _ = edges(include.shape[1])
    use = include[:, x]
    assignment = moves.swap[use]
    return (
        *_hit_counts(limits.tree, moves.caught, use),
        *_hit_counts(limits.opening, moves.caught, use),
        assignment.mean() / 2,
        (assignment > 0).sum(),
        (assignment < 0).sum(),
        (assignment == 0).sum(),
        moves.shared[use].sum(),
    )


_BASE = "total da pa wa ia oa probes_a db pb wb ib ob probes_b both known b_admitted b_representatives b_seconds"
_MOVE = "tree_strict tree_hits tree_parents tree_rate tree_edges tree_all opening_strict opening_hits opening_parents opening_rate opening_edges opening_all assignment favorable reversed unchanged same_tree"
_JOINT = "joint_parents joint_mean joint_cases joint_total"
_HEADER = "method pairs " + _BASE + " reweighted " + _MOVE + " " + _JOINT


def _summary(pop, policy, outcome, select, novel, move, limits):
    p = pop.study.pairs
    result = tally(p, outcome, select)
    d = outcome.total
    mass = pop.mass[select]
    reweighted = (d[select] * mass).sum() / mass.sum()
    if pop.cohort <= 3:
        eligible = select & novel.new_a[:, None] & novel.new_h
        joint = (
            *equal_parent(d, eligible),
            int(eligible.sum()),
            int(d[eligible].sum()),
        )
    else:
        joint = (-1,) * 4
    return (
        policy.id,
        select.sum(),
        result.total,
        *result.current,
        *result.later,
        result.both,
        result.known,
        *result.cost,
        reweighted,
        *_metrics(move, limits, select),
        *joint,
    )


def _edges_by_parent(p, policy, move, limits, novel, d):
    """Restore parent-weighted diagnostics without treating A contexts as independent."""
    if move is None:
        return
    for j in range(0, p.shape[1], 4):
        index = slice(j, j + 4)
        gt = limits.tree[:, index] > 0
        go = limits.opening[:, index] > 0
        gain = move.swap[:, index]
        hit = move.caught[:, index]
        both = novel.new_a[:, None] & novel.new_h[index]
        yield (
            policy.id,
            p.second.ids[j],
            gt.sum(),
            (gt & hit).sum(),
            go.sum(),
            (go & hit).sum(),
            gain.sum(),
            (gain > 0).sum(),
            (gain < 0).sum(),
            move.over[index].sum(),
            move.deficit[index].sum(),
            both.sum(),
            d[:, index][both].sum(),
        )


def _save_checks(pop, novel, limits, path):
    p = pop.study.pairs
    bound = share_bounds(p)
    write(path / "clique.tsv", "b1 b2 witness", bound.witness)
    write(path / "vertices.tsv", "goal", ((n,) for n in bound.nodes))
    write(path / "first.tsv", "goal new", zip(p.first.ids, novel.new_a, strict=True))
    write(
        path / "second.tsv",
        "goal singleton new contrast excluded best first shared",
        zip(
            p.second.ids,
            p.second.k,
            novel.new_h,
            novel.new_contrast,
            novel.excluded,
            pop.study.ref.best,
            pop.study.ref.first,
            pop.study.ref.shared,
            strict=True,
        ),
    )
    np.savez(path / "witness.npz", novel.witness, novel.old)
    if limits is not None:
        x, y = edges(p.shape[1])
        write(
            path / "strict.tsv",
            "left right tree_count tree_cost opening_count opening_cost",
            zip(
                p.second.ids[x],
                p.second.ids[y],
                (limits.tree > 0).sum(axis=0),
                limits.tree.sum(axis=0),
                (limits.opening > 0).sum(axis=0),
                limits.opening.sum(axis=0),
                strict=True,
            ),
        )
        np.savez(path / "strict.npz", limits.tree, limits.opening)
    m = p.first.menu
    np.savez(
        path / "positions.npz",
        m.a,
        p.second.ids,
        p.second.loss,
        p.second.k,
        pop.study.actual,
        pop.study.training,
    )
    measures = (
        len(np.unique(m.r, axis=0)),
        bound.distinct,
        len(bound.nodes),
        novel.new_a.sum(),
        novel.new_h.sum(),
        novel.new_contrast.sum(),
        novel.excluded.sum(),
        pop.mass.sum(),
        int(p.exact.sum()),
    )
    write(
        path / "population.tsv",
        "r h lower_bound new_a new_h contrast excluded reweighted_pairs exact",
        [measures],
    )


def report(pop, novel, path):
    """Each policy gets one pair of physical trials per body, at fixed A and B."""
    path = Path(path)
    path.mkdir()
    study = pop.study
    p = study.pairs
    main = pop.cohort <= 3
    limits = p.edges() if main else None
    _save_checks(pop, novel, limits, path)
    cells = slices(pop)
    all_jobs = np.ones(p.shape, bool)
    summary = []
    groups = []
    parents = []
    costs = []
    means = p.physical(p.plans(Rows.mean(study.book.loss))).total
    blind = p.physical(p.plans(Rows.mean(p.second.loss))).total
    saved = path / "pair"
    saved.mkdir()
    for policy in study.policies():
        result = p.physical(policy.plans)
        d = result.total
        if policy.id == 6:
            same(d, p.exact, "privileged plan choices")
        parts = (-1,) * 3
        if policy.shared:
            same(d.sum(axis=0), study.actual[p.b, policy.codes], "one code for all A")
            splits = decomposition(study.actual, study.ref, policy.codes)
            parts = tuple(splits.sum(axis=0))
            same(
                splits.sum(axis=1),
                study.actual.max(axis=1) - d.sum(axis=0),
                "selector regret",
            )
        move = movement(study, policy, d, limits) if main else None
        parents.extend(_edges_by_parent(p, policy, move, limits, novel, d))
        row = _summary(pop, policy, result, all_jobs, novel, move, limits)
        summary.append(
            (
                *row,
                *parts,
                (d > means).sum(),
                (d < means).sum(),
                (d > blind).sum(),
                (d < blind).sum(),
                (d == p.exact).sum(),
                (p.exact - d).sum(),
            )
        )
        for af, bf, t, mask in cells:
            groups.append(
                (af, bf, t, *_summary(pop, policy, result, mask, novel, move, limits))
            )
        if main:
            cost = move.over
            costs.append(
                (
                    policy.id,
                    move.deficit.sum(),
                    (move.deficit > 0).sum(),
                    cost.sum(),
                    (cost > 0).sum(),
                    (cost < 0).sum(),
                    (cost == 0).sum(),
                )
            )
        # Preserve numeric provenance of every choice without materializing a
        # separate full motion trace for every use of a cached alternative.
        codes = np.empty(0, int) if policy.codes is None else policy.codes
        np.savez(
            saved / f"{policy.id}.npz",
            policy.plans.astype(np.int32),
            d.astype(np.uint8),
            codes,
        )
        del result
    write(
        path / "summary.tsv",
        _HEADER
        + " shift retention prediction above_average below_average above_blind below_blind optimal regret",
        summary,
    )
    write(path / "groups.tsv", "a b topology " + _HEADER, groups)
    write(
        path / "parents.tsv",
        "method parent tree hits opening hits_opening advantage wins losses over_common deficit joint_cases joint_total",
        parents,
    )
    write(
        path / "code.tsv",
        "method deficit strict over_common favorable reversed unchanged",
        costs,
    )
    return summary
