"""Numerical certificates for costly message collisions and price symmetry."""

from itertools import combinations

import numpy as np

from .data import CHARGE, Bank, Fold, Goals, locate, require, same
from .fit import write
from .prices import Rows, refit


def _signed(x, lo=0, hi=8):
    require(
        x.dtype.kind in "iu" and np.all((x >= lo) & (x <= hi)),
        "out-of-range physical count",
    )
    return x.astype(np.int64, copy=False)


class Regret:
    """Costs include all repetitions of an A and every copy of each B price."""

    def __init__(self, r, h, count):
        r, h, count = _signed(r, -1), _signed(h), _signed(count, 1, 1_000_000)
        require(
            r.ndim == h.ndim == 2
            and r.shape[1] == h.shape[1]
            and count.shape == (len(h),)
            and sum(map(int, count)) <= 1_000_000
            and np.all((r >= 0).any(axis=1)),
            "invalid profiles",
        )
        self.r, self.h, self.count = r, h, count
        self.values = np.where(r[:, None, :] >= 0, r[:, None, :] - h, -(1 << 40)).max(
            axis=2
        )

    def merge(self, profiles):
        require(
            len(profiles) > 0
            and len(profiles) == len(set(profiles))
            and all(0 <= i < len(self.h) for i in profiles),
            "invalid group",
        )
        ix = list(profiles)
        n = self.count[ix]
        common = self.r * n.sum() - n @ self.h[ix]
        bound = np.where(self.r >= 0, common, -(1 << 40)).max(axis=1)
        return int((self.values[:, ix] @ n - bound).sum())


def forced(game, anchors, budget):
    """Groups forced under the hypothesis that total loss is below budget."""
    require(
        len(anchors) > 0 and budget > 0 and len(set(anchors)) == len(anchors),
        "invalid anchors",
    )
    for x, y in combinations(anchors, 2):
        require(game.merge([x, y]) >= budget, "anchors could share")
    groups = [[i] for i in anchors]
    for i in range(len(game.h)):
        if i not in anchors:
            choices = [j for j, x in enumerate(anchors) if game.merge([x, i]) < budget]
            require(choices, "already impossible at pair level")
            if len(choices) == 1:
                groups[choices[0]].append(i)
    return groups


def attained(r, h, choices):
    """Common assignment across all As. Scores exclude the singleton constant."""
    r, h = _signed(r, -1), _signed(h)
    require(
        r.ndim == h.ndim == choices.ndim == 2
        and r.shape[1] == h.shape[1]
        and choices.shape[0] == len(r)
        and choices.dtype.kind in "iu"
        and np.all((choices >= 0) & (choices < r.shape[1])),
        "plan index",
    )
    now = np.take_along_axis(r, choices, axis=1)
    require(np.all(now >= 0), "unavailable plan")
    values = now.sum(axis=0) - h[:, choices].sum(axis=1)
    return values.max(axis=1), values.argmax(axis=1)


def obstruction(r, priority, charges, true, lo, hi):
    """Can each true optimum be beaten by changing just one price coordinate?"""
    r, charges, true = _signed(r, -1), _signed(charges, 0, 1), _signed(true)
    require(
        0 <= lo < len(true)
        and 0 <= hi < len(true)
        and lo != hi
        and true[lo] > 1
        and true[hi] < 1,
        "separation",
    )
    value = np.where(r >= 0, r - charges @ true, -(1 << 40))
    opt = value == value.max(axis=1, keepdims=True)
    require(np.all((r >= 0).any(axis=1)), "no choices")

    def bound(coordinate, step):
        # q pays step more than p on that one price and no others. If step
        # is +1 require a gain of at least one A declaration at x<=1 and
        # respect priority on equality. For -1 the boundary is open at x>1.
        delta = np.zeros(len(true), int)
        delta[coordinate] = step
        beaten = np.zeros_like(opt)
        for p, row in enumerate(charges):
            for q in np.flatnonzero((charges == row + delta).all(axis=1)):
                diff = r[:, q] - r[:, p]
                win = (
                    (diff >= step)
                    if step < 0
                    else (
                        (diff > step)
                        | ((diff == step) & (priority[:, q] < priority[:, p]))
                    )
                )
                beaten[:, p] |= (r[:, q] >= 0) & win
        return (~opt | beaten).all(axis=1)

    return bound(lo, 1), bound(hi, -1)


# Retrospective witnesses. Each anchor denotes one complete H class.
_MAIN = (3957, 4049, 4113, 4114, 4137, 4146, 4241)
_UNION = (3977, 4049, 4113, 4114, 4137, 4146, 4241, 6002)
_SEVEN = (2025, 2197, 2198, 2217, 2226, 2321, 2129)


def _small_table(fit, case, loss, jobs):
    if case == 1:
        return Rows.single(fit.loss[locate(fit.b_ids, _SEVEN)])
    # Two equal-weight averages, then six individual fitting examples.
    mixed = loss[locate(jobs, [3921, 4175, 3980, 6002])]
    pure = fit.loss[locate(fit.b_ids, [2217, 2226, 2129, 2197, 2198, 2321])]
    return refit(np.vstack((mixed, pure)), np.array([0, 0, 1, 1, 2, 3, 4, 5, 6, 7]), 8)


def _limit(folder, case, menu, jobs, loss, fit, anchors, budget):
    profile = loss @ CHARGE.T
    h, ix, back, n = np.unique(
        profile, axis=0, return_index=True, return_inverse=True, return_counts=True
    )
    game = Regret(menu.r, h, n)
    anchor = back[locate(jobs, anchors)]
    groups = forced(game, anchor, budget)
    lower = sum(game.merge(group) for group in groups)
    require(lower >= budget, "insufficient lower bound")
    book = _small_table(fit, case, loss, jobs)
    require(len(book.n) == len(anchors), "table size")
    want = game.values.sum(axis=0)[back]
    got, code = attained(menu.r, profile, menu.select(book))
    gap = want - got
    require(np.all(gap >= 0) and gap.sum() == budget, "attaining controller")
    table = []
    for group in groups:
        for i in group:
            row = [case, jobs[ix[group[0]]], jobs[ix[i]], n[i], game.merge(group)]
            row.extend(-1 if i == j else game.merge([i, j]) for j in anchor)
            table.append((*row, *([-1] * (8 - len(anchor)))))
    write(
        folder / f"lower{case}.tsv",
        "case anchor profile count group_loss "
        + " ".join(f"pair{j}" for j in range(8)),
        table,
    )
    write(
        folder / f"rows{case}.tsv",
        "code n joint L12 L17 L34 L68 L102 L136 L192 L196 L204 L238 L255",
        ((k, n, *s) for k, (n, s) in enumerate(zip(book.n, book.h, strict=True))),
    )
    write(
        folder / f"upper{case}.tsv",
        "goal profile code gap",
        zip(jobs, jobs[ix][back], code, gap, strict=True),
    )


def certify(base, folder):
    g = Goals(base)
    original, fit, tune, ordinary, uniform = (
        Bank(base, g, k)
        for k in (Fold.EARLIER, Fold.FIT, Fold.TUNE, Fold.COMPARE, Fold.UNIFORM)
    )
    folder.mkdir()
    menu = ordinary.menu
    _limit(folder, 1, menu, ordinary.b_ids, ordinary.loss, fit, _MAIN, 18)
    _limit(
        folder,
        6,
        menu,
        np.r_[ordinary.b_ids, uniform.b_ids],
        np.vstack([ordinary.loss, uniform.loss]),
        fit,
        _UNION,
        12,
    )
    all_old = np.vstack([b.loss for b in (original, fit, tune)])
    same(all_old[:, 2], all_old[:, 3], "prior strong loss symmetry")
    group = uniform.b_ids[g.meta(uniform.b_ids)[:, 4] == 16]
    loss = uniform.loss[locate(uniform.b_ids, group)]
    target = loss[locate(group, 6002)]
    low, high = obstruction(menu.r, menu.priority, CHARGE, target, 2, 3)
    lower = min(low.sum(), high.sum()) * (loss == target).all(axis=1).sum()
    # Candidate rows restricted to the convex hull of earlier fitting goals.
    # The first is a half mixture, the second is a literal fit price.
    h = fit.loss[locate(fit.b_ids, [2004, 2321, 2001])]
    book = refit(h, np.array([0, 0, 1]), 2)
    got, code = attained(menu.r, loss @ CHARGE.T, menu.select(book))
    gap = menu.values(loss).sum(axis=0) - got
    require(lower > 0 and gap.sum() == lower, "symmetry certificate")
    write(
        folder / "sides.tsv",
        "goal lower_or_equal higher",
        zip(menu.ids, low, high, strict=True),
    )
    write(
        folder / "symmetry.tsv",
        "b L17 L34 code regret",
        zip(group, loss[:, 2], loss[:, 3], code, gap, strict=True),
    )
