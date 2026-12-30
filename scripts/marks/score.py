"""What the two pieces actually earned under each permitted price."""

from dataclasses import dataclass
from math import lcm

import numpy as np

from scripts.advance.data import locate, require, same
from scripts.advance.decisions import First, Pairs, Second
from scripts.advance.prices import Projection, Rows

from .geometry import compile_grid
from .records import HandOff, work_digest
from .value import ACTIVE, fit_rows, key


def mass(groups, balanced):
    """Integer weights preserving the exact maximizer under each population."""
    require(groups.ndim == 1 and len(groups) > 0, "missing groups")
    if not balanced:
        return np.ones(len(groups), np.int64)
    _, ix, n = np.unique(groups, return_inverse=True, return_counts=True)
    return lcm(*map(int, n)) // n[ix]


def _weights(w, n):
    require(
        w.shape == (n,)
        and w.dtype.kind in "iu"
        and np.all((w > 0) & (w <= 1_000_000))
        and w.sum() <= 1_000_000,
        "positive job weights",
    )
    return w.astype(np.int64)


def choices(j, k, w):
    """Best fixed price, best one per identical input and best per drawing."""
    w = _weights(w, len(j))
    require(
        j.shape == (len(w), 7)
        and j.dtype.kind in "iu"
        and k.ndim == 2
        and len(k) == len(w),
        "price dimensions",
    )
    totals = w[:, None] * j.astype(np.int64)
    unique, inverse = np.unique(k, axis=0, return_inverse=True)
    grouped = np.zeros((len(unique), 7), np.int64)
    np.add.at(grouped, inverse.ravel(), totals)
    fixed = np.full(len(j), ACTIVE[totals.sum(axis=0).argmax()])
    return (
        fixed,
        ACTIVE[grouped.argmax(axis=1)[inverse.ravel()]],
        ACTIVE[j.argmax(axis=1)],
    )


def decomposition(j, f, d, sent):
    """On the shifted population each menu or prediction term may be negative."""
    n = len(j)
    require(
        f.shape == d.shape == j.shape == (n, 7)
        and sent.shape == (n,)
        and sent.dtype.kind in "iu",
        "projection shapes",
    )
    row = np.arange(n)
    full = f.argmax(axis=1)
    menu = d.argmax(axis=1)
    chosen = locate(ACTIVE, sent)
    j, f, d = [x.astype(np.int64) for x in (j, f, d)]
    a, b, c = j[row, full], j[row, menu], j[row, chosen]
    return np.column_stack(
        (
            j.max(axis=1) - a,
            a - b,
            b - c,
            f[row, full] - f[row, chosen],
            d[row, menu] - d[row, chosen],
        )
    )


def totals(p, plans):
    result = p.physical(plans)
    return np.column_stack(
        (
            result.current.sum(axis=0),
            result.later.sum(axis=0),
            result.both.sum(axis=0),
            result.known.sum(axis=0),
        )
    )


class Accounts:
    """The handoff, first policy and seven sets of paid totals are independent of forecasts."""

    def __init__(self, a, b):
        self.first = First(a)
        self.b = b
        self.plans = self.first.choose(fit_rows())[:, ACTIVE]
        work = HandOff(a, b)
        self.paid = np.stack([work.count(c) for c in self.plans.T], axis=1)
        self.j = self.paid[:, :, 0] + self.paid[:, :, 6]
        self.direct = Projection(self.first.menu, fit_rows())
        value = self.direct.scores(b.loss)[:, ACTIVE] + len(self.plans) * b.k[:, None]
        same(value, self.j, "price accounting and per-member join disagree")


@dataclass(frozen=True)
class Bounds:
    fixed: np.ndarray
    key: np.ndarray
    best: np.ndarray
    blind: np.ndarray
    exact: np.ndarray

    def code(self, number):
        require(number in (15, 16, 17), "not a price bound")
        return (self.fixed, self.key, self.best)[number - 15]


_POPCOUNT = np.array([i.bit_count() for i in range(256)], np.int8)


@dataclass(frozen=True)
class Panel:
    batch: object
    pairs: Pairs
    choices: np.ndarray
    inputs: np.ndarray
    full: np.ndarray
    paid: np.ndarray
    j: np.ndarray
    exact: np.ndarray

    def assign(self, sent):
        require(
            sent.shape == (len(self.j),) and sent.dtype.kind in "iu", "one price per B"
        )
        return self.choices[:, locate(ACTIVE, sent)]

    def bounds(self, w):
        w = _weights(w, len(self.j))
        p = self.pairs
        blind = p.plans(Rows(np.array([w.sum()]), (w @ p.second.loss)[None, :]))
        loss, ix = np.unique(p.second.loss, axis=0, return_inverse=True)
        exact = p.plans(Rows.single(loss))[:, ix.ravel()]
        same(p.value(exact, p.b), p.exact, "unattainable privileged maximum")
        advantage = p.value(blind, p.b) @ w
        # Independently enumerate every allowed first partition for this mean.
        table = p.first.menu.r * w.sum() - w @ p.second.h
        same(
            advantage,
            np.where(p.first.menu.r >= 0, table, -(1 << 50)).max(axis=1)
            + w @ p.second.k,
            "blind maximum",
        )
        return Bounds(*choices(self.j, self.inputs, w), blind, exact)

    def delta(self, baseline):
        """For each B and alternative price, compare actual plans and member bits."""
        p = self.pairs
        base = p.check(baseline)
        a, b = p.first, p.second

        def paid(rows):
            x = a.declared[rows]
            y = b.declared[p.b, a.part[rows]]
            return x, y, _POPCOUNT[x] + _POPCOUNT[y]

        now, later, old = paid(base)
        result = []
        for selected in self.choices.T:
            new = selected[:, None]
            first = a.menu.a[new, 3] != a.menu.a[base, 3]
            # Some diagnostic alternatives repeat a canonical plan verbatim.
            after = ~first & (a.menu.a[new, 4:8] != a.menu.a[base, 4:8]).any(axis=-1)
            x, y, total = paid(new)
            difference = total - old
            fields = (
                first,
                after,
                _POPCOUNT[x & ~now],
                _POPCOUNT[now & ~x],
                _POPCOUNT[y & ~later],
                _POPCOUNT[later & ~y],
                difference > 0,
                difference < 0,
                np.maximum(difference, 0),
                np.maximum(-difference, 0),
            )
            result.append(
                np.stack([v.sum(axis=0, dtype=np.int64) for v in fields], axis=1)
            )
        z = np.stack(result, axis=1)
        same(
            z[:, :, 2] - z[:, :, 3] + z[:, :, 4] - z[:, :, 5],
            z[:, :, 8] - z[:, :, 9],
            "member signs",
        )
        same(z[:, :, 8] - z[:, :, 9], self.j - old.sum(axis=0)[:, None], "joint signs")
        return z


def restrict(accounts, batch):
    first, b = accounts.first, accounts.b
    ix = locate(b.b_ids, batch.ids)
    require(len(ix) > 0 and len(np.unique(ix)) == len(ix), "duplicate or empty panel")
    pairs = Pairs(first, Second(b, batch.ids))
    for k, c in enumerate(accounts.plans.T):
        same(
            totals(pairs, c[:, None]),
            accounts.paid[ix, k],
            "work differs after handoff",
        )
    j = accounts.j[ix]
    exact = pairs.exact.sum(axis=0)
    require(np.all(exact >= j.max(axis=1)), "price above exact planning")
    return Panel(
        batch,
        pairs,
        accounts.plans,
        key(compile_grid(batch.grid)),
        b.d[ix],
        accounts.paid[ix],
        j,
        exact,
    )


_OUTCOMES = "A A_survey A_missing A_paid A_optional A_probes B B_survey B_missing B_paid B_optional B_probes both known"
_VALUE = "total " + _OUTCOMES
_LOSS = "shift menu prediction fit_full fit_small"
_DELTA = (
    "opening later A_gains A_losses B_gains B_losses better_pairs worse_pairs gain loss"
)


def _sum(w, mask, t):
    return w[mask] @ t[mask]


def _members(rows):
    yield -1, np.ones(len(rows), bool)
    for k in np.unique(rows):
        yield k, rows == k


def _strata(c, batch):
    impossible = (batch.grid[:, :, 0] > c.effective).any(axis=1)
    available = (c.bits[:, :, :, :2] > 0) & (
        c.caps[:, :, :, None] >= c.needs[:, None, None, :]
    )
    limited = ~available.any(axis=(1, 2)).all(axis=1)
    return np.where(impossible, 2, limited.astype(int))


def _fixed(policy, p):
    yield 18, policy.blind
    yield 19, policy.exact
    for i in [1, 2, 3]:
        yield 19 + i, p.first.control(i)


def _cost(v):
    return np.column_stack((v[:, 0] + v[:, 6], v))


def _all_prices(panel, b, f, d):
    from .material import tsv

    ids = panel.batch.ids
    (b / "work.sha256").write_text(work_digest(ids, panel.j) + "\n", encoding="ascii")
    tsv(
        b / "values.tsv",
        f"id code J fit_full fit_small {_OUTCOMES}",
        (
            (job, k, panel.j[i, col], f[i, col], d[i, col], *panel.paid[i, col])
            for i, job in enumerate(ids)
            for col, k in enumerate(ACTIVE)
        ),
    )


def _counts(panel, policy, f, d, w):
    i = panel.pairs.b
    j = panel.j
    winning = j.max(axis=1)
    blind = panel.pairs.value(policy.blind, i).sum(axis=0)
    fixed, shared, each = [j[i, locate(ACTIVE, policy.code(k))] for k in (15, 16, 17)]
    same(each, winning, "wrong best prices")
    require(
        w @ fixed <= w @ shared <= w @ each <= w @ panel.exact
        and w @ fixed <= w @ blind <= w @ panel.exact,
        "inconsistent hindsight bounds",
    )
    return np.column_stack(
        (
            w,
            policy.fixed,
            policy.key,
            policy.best,
            (j == winning[:, None]) @ (1 << ACTIVE),
            fixed,
            shared,
            each,
            blind,
            panel.exact,
            ACTIVE[f.argmax(axis=1)],
            ACTIVE[d.argmax(axis=1)],
        )
    )


def report(panel, labels, predictions, small, output):
    """Report one population. Never select again when describing a slice."""
    from .material import tsv
    from .value import codes, matrix_scores

    b, p, j = panel.batch, panel.pairs, panel.j
    ids = b.ids
    n = len(ids)
    require(
        small.shape == panel.full.shape
        and small.dtype.kind in "iu"
        and np.all((0 <= small) & (small <= panel.full)),
        "small forecast exceeds true work",
    )
    require(
        labels.ndim == 1
        and labels.dtype.kind in "iu"
        and np.all(labels > 0)
        and len(labels) == len(np.unique(labels))
        and not np.isin(labels, np.arange(15, 23)).any()
        and predictions.shape == (len(labels), n)
        and predictions.dtype.kind in "iu"
        and np.isin(predictions, ACTIVE).all(),
        "policy roster",
    )
    f = matrix_scores(panel.full)
    d = matrix_scores(small)
    for method, scores in [(11, d), (13, f)]:
        same(
            predictions[labels == method],
            codes(scores)[None, :],
            "wrong calibrated price",
        )
    _, representative, inverse = np.unique(
        panel.inputs, axis=0, return_index=True, return_inverse=True
    )
    levels = inverse.ravel()
    for method, sent in zip(labels, predictions, strict=True):
        if method not in (3, 5, 6, 13, 14):
            same(
                sent,
                sent[representative[levels]],
                "different prices on equal menu inputs",
            )
    output.mkdir(exist_ok=False, parents=True)
    _all_prices(panel, output, f, d)
    groups = list(_members(b.group))
    strata = _strata(compile_grid(b.grid), b)
    layers = list(_members(strata))[1:]
    result = []
    loss = []
    cuts = []
    moves = []
    jobs = []
    prescribed = [
        (11, panel.delta(panel.assign(codes(d)))),
        (13, panel.delta(panel.assign(codes(f)))),
    ]
    for balanced in (0, 1):
        w = mass(b.group, balanced)
        bounds = panel.bounds(w)
        limits = _counts(panel, bounds, f, d, w)
        jobs.extend(
            (balanced, job, b.group[i], strata[i], levels[i], *limits[i])
            for i, job in enumerate(ids)
        )
        deltas = [*prescribed, (18, panel.delta(bounds.blind))]

        def add(method, v, balanced=balanced, w=w):
            for k, sel in groups:
                result.append(
                    (balanced, method, k, sel.sum(), w[sel].sum(), *_sum(w, sel, v))
                )
            for k, sel in layers:
                cuts.append(
                    (balanced, method, k, sel.sum(), w[sel].sum(), *_sum(w, sel, v))
                )

        for method, plans in _fixed(bounds, p):
            add(method, _cost(totals(p, plans)))
        submitted = list(zip(labels, predictions, strict=True))
        for method, sent in [*submitted, *[(k, bounds.code(k)) for k in (15, 16, 17)]]:
            chosen = locate(ACTIVE, sent)
            v = _cost(panel.paid[p.b, chosen])
            add(method, v)
            terms = decomposition(j, f, d, sent)
            same(
                terms[:, :3].sum(axis=1),
                j.max(axis=1) - v[:, 0],
                "signed loss mismatch",
            )
            require((terms[:, 3:] >= 0).all(), "negative fitting loss")
            for k, sel in groups:
                vals = terms[:, :3]
                signs = np.column_stack((np.maximum(vals, 0), np.maximum(-vals, 0)))
                loss.append(
                    (
                        balanced,
                        method,
                        k,
                        w[sel].sum(),
                        *_sum(w, sel, terms),
                        *_sum(w, sel, signs),
                    )
                )
            for base, all_moves in deltas:
                delta = all_moves[p.b, chosen]
                net = delta[:, 8] - delta[:, 9]
                change = np.column_stack(
                    (net > 0, net < 0, np.maximum(net, 0), np.maximum(-net, 0))
                )
                for k, sel in groups:
                    moves.append(
                        (
                            balanced,
                            method,
                            base,
                            k,
                            w[sel].sum(),
                            *_sum(w, sel, delta),
                            *_sum(w, sel, change),
                        )
                    )
    tsv(
        output / "jobs.tsv",
        "weight id group stratum key mass fixed shared best winners J_fixed J_shared J_best blind exact full small",
        jobs,
    )
    tsv(output / "scores.tsv", f"weight method group drawings mass {_VALUE}", result)
    tsv(output / "strata.tsv", f"weight method stratum drawings mass {_VALUE}", cuts)
    tsv(
        output / "loss.tsv",
        f"weight method group mass {_LOSS} shift_cost menu_cost prediction_cost shift_gain menu_gain prediction_gain",
        loss,
    )
    tsv(
        output / "moves.tsv",
        f"weight method reference group mass {_DELTA} better_jobs worse_jobs job_gain job_loss",
        moves,
    )
