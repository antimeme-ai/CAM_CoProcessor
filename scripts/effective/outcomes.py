"""What a forecast changes on the two actual pieces after a fixed handoff."""

from dataclasses import dataclass
from enum import IntEnum
from hashlib import sha256
from pathlib import Path

import numpy as np

from scripts.advance.data import Bank, Fold, Goals, locate, require, same, table
from scripts.advance.decisions import First, Pairs, Second
from scripts.advance.prices import Rows

from .census import BASE, CODES, write
from .drawings import Kind

_POP = np.array([i.bit_count() for i in range(256)], np.int64)


class Metric(IntEnum):
    N = 0
    SWITCH = 1
    CONTEXTS = 2
    PIECES = 3
    OLD = 4
    NEW = 5
    NET = 6
    CHANGED = 7
    OPENING = 8
    LATER = 9
    UP = 10
    DOWN = 11
    LEVEL = 12
    OPEN_UP = 13
    OPEN_DOWN = 14
    LATER_UP = 15
    LATER_DOWN = 16
    GAIN_A = 17
    LOSS_A = 18
    GAIN_B = 19
    LOSS_B = 20
    A_FOR_B = 21
    B_FOR_A = 22


M = Metric
HEADER = " ".join(m.name.lower() for m in M)


class Impact:
    """One fixed change in code across all A jobs and all eight bodies."""

    def __init__(self, old, new, before, after):
        self.old, self.new = old, new
        self.was = _POP[old].sum(axis=1)
        self.now = _POP[new].sum(axis=1)
        self.delta = self.now - self.was
        self.change = np.where(
            before[:, 0] != after[:, 0], 2, (before != after).any(axis=1)
        )
        require(
            (np.all(old == new, axis=1) | (self.change > 0)).all(),
            "different declarations for one tree",
        )

    def numbers(self, switched):
        up, down = self.delta > 0, self.delta < 0
        opening, later = self.change == 2, self.change == 1
        ga, gb = (self.new & ~self.old).T
        la, lb = (self.old & ~self.new).T

        def count(x):
            return _POP[x].sum()

        result = np.array(
            [
                1,
                switched,
                len(self.old),
                16 * len(self.old),
                self.was.sum(),
                self.now.sum(),
                self.delta.sum(),
                np.count_nonzero(self.change),
                opening.sum(),
                later.sum(),
                up.sum(),
                down.sum(),
                (self.delta == 0).sum(),
                (opening & up).sum(),
                (opening & down).sum(),
                (later & up).sum(),
                (later & down).sum(),
                count(ga),
                count(la),
                count(gb),
                count(lb),
                count(la & gb),
                count(lb & ga),
            ],
            np.int64,
        )
        require(
            result[M.NET]
            == result[M.GAIN_A]
            + result[M.GAIN_B]
            - result[M.LOSS_A]
            - result[M.LOSS_B],
            "unpaired piece difference",
        )
        return result


class Study:
    def __init__(self, root):
        self.goals = g = Goals(root)
        bank = Bank(Path(root), g, Fold.COMPARE)
        self.first = a = First(bank)
        self.second = b = Second(bank)
        pair = Pairs(a, b)
        data = (BASE / "311.bin").read_bytes()
        require(
            sha256(data).hexdigest()
            == "4fdf0322f7d03c4953dc124ca0d37f50d9e4c7ea84e9bea3c7926fc3b85a9004",
            "model release",
        )
        p = np.frombuffer(data, dtype="<u4", offset=44, count=8 * 13).reshape(8, 13)
        self.price = Rows(p[:, 0], p[:, 1:])
        same(np.flatnonzero(self.price.active), CODES, "active prices")
        self.chosen = a.choose(self.price)
        self.command = np.zeros((8, len(a.ids), 5), np.int64)
        self.declarations = np.zeros((8, len(b.ids), len(a.ids), 2), np.uint8)
        for k in CODES:
            rows = self.chosen[:, k]
            self.command[k] = a.menu.a[rows, 3:8]
            self.declarations[k, :, :, 0] = a.declared[rows]
            self.declarations[k, :, :, 1] = b.declared[:, a.part[rows]]
            same(
                _POP[self.declarations[k]].sum(axis=-1),
                pair.physical(rows[:, None]).total.T,
                "unmatched trial counts",
            )

    def compare(self, b, k, l):
        require(k in CODES and l in CODES, "inactive message")
        j = locate(self.second.ids, b)
        return Impact(
            self.declarations[k, j],
            self.declarations[l, j],
            self.command[k],
            self.command[l],
        )


def read_transitions(path):
    # Reuse of original physical outcomes is restricted to this exact census.
    require(
        sha256(path.read_bytes()).hexdigest()
        == "98e051f1a3c5a56224c0efb3222e05f6cc2707d38acc882d018ce98ca4374dc4",
        "expected the complete native census",
    )
    return table(path, 15)


def rates(by_job):
    """Mean of rates calculated separately for each eligible B."""
    x = by_job[by_job[:, M.N] > 0]
    if not len(x):
        return None
    denom = np.repeat(x[:, M.PIECES, None], len(M), axis=1)
    denom[:, :2] = x[:, M.N, None]
    denom[:, M.CONTEXTS] = x[:, M.CONTEXTS]
    denom[:, M.CHANGED : M.GAIN_A] = x[:, M.CONTEXTS, None]
    denom[:, M.A_FOR_B :] //= 2
    return (x / denom).mean(axis=0)


def worst(study, t):
    """One original-to-edit choice per B. The original wins a tie."""
    rows = {}
    for b, kind, pred, k, x, y, _, *slots in t:
        for i, z in enumerate([x, y]):
            if z in (k, 255):
                continue
            c = study.compare(b, k, z)
            loss = c.delta.sum()
            if loss >= 0:
                continue
            key = (pred, b)
            candidate = (
                loss,
                kind,
                *slots[4 * i : 4 * i + 4],
                k,
                z,
                c.was.sum(),
                c.now.sum(),
            )
            if key not in rows or candidate < rows[key]:
                rows[key] = candidate
    out = []
    for (p, b), (loss, kind, i, v, j, w, k, z, old, new) in sorted(rows.items()):
        out.append((p, b, kind, k, z, i, v, j, w, old, new, loss))
    return np.array(out, np.int64).reshape(-1, 12)


@dataclass
class Summary:
    totals: np.ndarray
    means: np.ndarray
    effects: np.ndarray
    examples: np.ndarray
    jobs: np.ndarray
    by_a: np.ndarray


def scopes():
    for k in Kind:
        yield int(k), [k]
    for rule in range(1, 5):
        yield 100 + rule, [k for k in Kind if k.rule == rule]
    yield 105, [1, 2, 3, 5, 7]  # single increases
    yield 106, [4, 6, 8]  # single decreases
    yield 107, [3, 4, 5, 6]  # optional singles
    yield 108, [7, 8]  # required singles
    yield 109, [11, 12]  # active pairs touching witness stock
    yield 110, [11, 12, 13]  # optional active pairs
    yield 0, list(Kind)


def summarize(study, t):
    # The original, first orientation and second orientation stay paired.
    # Cache only the physical effect of a given message transition at fixed B.
    values = {}
    extremes = {}
    alternatives = {}
    by_a = np.zeros((2, len(study.first.ids), 2), np.int64)
    by_job = np.zeros((2, len(Kind) + 1, 3, len(study.second.ids), len(M)), np.int64)

    def effect(b, old, new):
        key = (b, old, new)
        if key not in values:
            c = study.compare(b, old, new)
            numbers = c.numbers(old != new)
            values[key] = (
                numbers,
                c.delta.argmin(),
                c.delta.min(),
                c.delta.argmax(),
                c.delta.max(),
                np.column_stack((c.delta.clip(min=0), -c.delta.clip(max=0))),
            )
        return values[key]

    for b, kind, p, k, x, y, n, *slots in t:
        j = locate(study.second.ids, b)
        baseline, seen = alternatives.setdefault((p, b), (k, set()))
        require(baseline == k, "different original codes")
        seen.update(z for z in (x, y) if z != 255)
        pairs = [(k, x)] if y == 255 else [(k, x), (k, y), (x, y)]
        for direction, (old, new) in enumerate(pairs):
            row, low, loss, high, gain, signed = effect(b, old, new)
            by_job[p - 1, kind, direction, j] += n * row
            if old == new:
                continue
            if direction < 2:
                by_a[p - 1] += n * signed
            # One most negative and one most positive individual A context
            # per predictor, separately for edits and orientation exchanges.
            for i, delta, sense in ((low, loss, -1), (high, gain, 1)):
                if delta * sense <= 0:
                    continue
                key = (p, 1 if direction < 2 else 2, sense)
                case = (-delta * sense, b, kind, direction + 1, i, old, new, *slots)
                if key not in extremes or case < extremes[key]:
                    extremes[key] = case

    totals = []
    means = []
    for p, data in enumerate(by_job, 1):
        for scope, members in scopes():
            by_direction = data[members].sum(axis=0)
            for direction, group in enumerate(
                [*by_direction, by_direction[:2].sum(axis=0)], 1
            ):
                if scope == 0 and direction != 4:
                    continue
                if direction in (2, 3) and all(
                    Kind(k).orientations == 1 for k in members
                ):
                    continue
                eligible = np.count_nonzero(group[:, M.N])
                changed = np.count_nonzero(group[:, M.SWITCH])
                totals.append(
                    (p, scope, direction, eligible, changed, *group.sum(axis=0))
                )
                rate = rates(group)
                if rate is not None:
                    means.append((p, scope, direction, eligible, *rate))
    jobs = []
    first = []
    for (p, b), (k, seen) in sorted(alternatives.items()):
        j = locate(study.second.ids, b)
        parent = study.goals.meta([b])[0, 8]
        pooled = by_job[p - 1, :, :2, j].sum(axis=(0, 1))
        initial, extra = divmod(pooled[M.OLD], pooled[M.N])
        require(extra == 0, "inconsistent original declarations")
        options = [initial, *(values[(b, k, z)][0][M.NEW] for z in seen if z != k)]
        jobs.append(
            (
                p,
                b,
                parent,
                k,
                pooled[M.N],
                pooled[M.SWITCH],
                initial,
                min(options),
                max(options),
                pooled[M.NET],
            )
        )
    for p in sorted({p for p, _ in alternatives}):
        win, loss = by_a[p - 1].T
        require(
            (win - loss).sum() == sum(row[-1] for row in jobs if row[0] == p),
            "mismatched A and B totals",
        )
        first.extend((p, a, w, l, w - l) for a, w, l in zip(study.first.ids, win, loss))
    effects = []
    for (b, k, l), (numbers, low, loss, high, gain, _) in sorted(values.items()):
        effects.append(
            (b, k, l, study.first.ids[low], loss, study.first.ids[high], gain, *numbers)
        )
    examples = []
    for (p, contrast, sense), (_, b, kind, direction, i, old, new, *slots) in sorted(
        extremes.items()
    ):
        c = study.compare(b, old, new)
        examples.append(
            (
                p,
                contrast,
                sense,
                b,
                kind,
                direction,
                study.first.ids[i],
                old,
                new,
                *slots,
                c.delta[i],
                c.was[i],
                c.now[i],
                *c.old[i],
                *c.new[i],
                *study.command[old, i],
                *study.command[new, i],
            )
        )
    return Summary(
        np.array(totals, np.int64),
        np.array(means),
        np.array(effects, np.int64),
        np.array(examples, np.int64).reshape(-1, 34),
        np.array(jobs, np.int64).reshape(-1, 10),
        np.array(first, np.int64).reshape(-1, 5),
    )


def score(root, census, output, exe):
    from . import controls

    study = Study(root)
    t = read_transitions(census / "transitions.tsv")
    report = summarize(study, t)
    adverse = worst(study, t)
    examples = controls.examine(study, exe)
    output.mkdir(parents=True, exist_ok=False)
    write(
        output / "totals.tsv",
        "predictor scope contrast jobs switched_jobs " + HEADER,
        report.totals,
    )
    headings = "predictor scope contrast jobs " + HEADER
    np.savetxt(
        output / "rates.tsv",
        report.means,
        delimiter="\t",
        fmt=["%d"] * 4 + ["%.14g"] * len(M),
        header="\t".join(headings.split()),
        comments="",
    )
    write(
        output / "effects.tsv",
        "b from to min_a min_delta max_a max_delta " + HEADER,
        report.effects,
    )
    write(output / "worst.tsv", "predictor b kind from to i v j w old new net", adverse)
    write(
        output / "examples.tsv",
        "predictor contrast sign b kind direction a from to i v j w i2 v2 j2 w2 net old new old_a old_b new_a new_b old_first old_next1 old_next2 old_next3 old_next4 new_first new_next1 new_next2 new_next3 new_next4",
        report.examples,
    )
    write(
        output / "jobs.tsv",
        "predictor b parent code variants switches original worst best pooled_net",
        report.jobs,
    )
    write(output / "first_jobs.tsv", "predictor a gained lost pooled_net", report.by_a)
    controls.save(output, examples)
    print(
        f"{len(t)} observed transitions, {len(report.effects)} distinct B and code comparisons"
    )
