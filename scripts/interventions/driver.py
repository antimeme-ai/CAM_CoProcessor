"""Train only on fitting streams, then fix shortlists before seeing any audit."""

from __future__ import annotations

import csv
import subprocess
from concurrent.futures import ProcessPoolExecutor
from dataclasses import astuple, dataclass, fields
from time import perf_counter

import numpy as np

from .learner import Arm, Diagnostics, fit, quantize
from .metrics import assess, shortlist

SEEDS = (11, 23, 37, 53, 71)
MODELS = tuple((arm, seed) for arm in Arm for seed in SEEDS)
LIVE = MODELS.index((Arm.JOINT, 11))


def _counts(public):
    counts = np.diff(public.offsets)
    missing = np.flatnonzero(counts <= 0)
    if len(missing):
        raise ValueError(
            f"generated fixture has no openings at {public.keys[missing[0]]}"
        )
    return counts


def compare_public(offer, audit):
    _counts(offer)
    for name in ("keys", "offsets", "x", "info", "u"):
        if not np.array_equal(getattr(offer, name), getattr(audit, name)):
            raise ValueError(f"{name} changed between offer and audit")


def verify_counts(fold, counts):
    """Counts of pieces in states where not a single declaration is obtainable."""
    expected = ((4608, 4992, 4976, 2172, 2136), (4032, 4296, 4288, 1836, 1808))
    if fold in (2, 3) and not np.array_equal(counts, expected[fold - 2]):
        raise ValueError(
            f"zero-declaration masses disagree with review 04, got {counts}"
        )


def check_pass(record, key, info, rows, stop, result, model):
    """Match the Rust execution with an independently selected audited tree."""
    column = -2 if model is None else model
    codes = (0, 0) if model is None else result.proposals[model, :2]
    selected = result.winners[1, column]
    cost = result.values[1, column, 6:8]
    if selected:
        outcome = rows[np.searchsorted(info[:, 0], selected)]
    else:
        done = int(key[2]).bit_count() if stop[0] == 0 else 0
        outcome = (done, done, stop[0], 0, stop[1], 0, 0, 0, *([0] * 8))
    expected = np.array(
        [*key, len(info), *codes, selected, *cost, *outcome], dtype=np.uint32
    )
    if not np.array_equal(record, expected):
        idx = np.flatnonzero(record != expected)
        raise ValueError(
            f"trial {key} model {model}, fields {idx}, "
            f"expected {expected[idx]}, observed {record[idx]}"
        )


@dataclass(frozen=True)
class Collisions:
    unique_inputs: int
    conflicting_inputs: int
    candidates_with_conflict: int
    tied_states: int
    unreachable_1: int
    unreachable_2: int


def _duplicates(rows, labels):
    """Numeric identity of unrounded feature rows, grouped without using labels."""
    a = np.ascontiguousarray(rows, dtype=np.float64)
    key = a.view(np.dtype((np.void, a.strides[0]))).ravel()
    unique, group = np.unique(key, return_inverse=True)
    lo = np.full(len(unique), 9, dtype=np.uint8)
    hi = np.zeros_like(lo)
    np.minimum.at(lo, group, labels)
    np.maximum.at(hi, group, labels)
    return group, lo != hi


def conflicts(public, labels):
    """Count conflicting calibration targets and unavoidable decision ties separately.

    Any one input row could receive the largest score in the entire state. If
    its best label is third among identical inputs, tied scores cannot offer
    that opening at width two. Another optimum on a different row could still win.
    """
    group, _ = _duplicates(public.x, np.zeros(len(public.x), dtype=np.uint8))
    counts = _counts(public)
    encoded = np.column_stack((np.repeat(group, counts), public.u))
    global_id, conflict = _duplicates(encoded, labels)
    tied = one = two = 0
    sizes = public.sizes
    for i, (start, end) in enumerate(zip(public.offsets, public.offsets[1:])):
        if end - start < 2:
            continue
        q = labels[start:end]
        ids = global_id[start:end]
        if q.min() == q.max() or not conflict[ids].any():
            continue
        _, local = _duplicates(public.u[start:end], q)
        if not local.any():
            continue
        tied += 1
        position = min(
            np.count_nonzero(ids[:j] == ids[j]) for j in np.flatnonzero(q == q.max())
        )
        one += int(sizes[i]) * (position >= 1)
        two += int(sizes[i]) * (position >= 2)
    return Collisions(
        len(conflict),
        int(conflict.sum()),
        int(conflict[global_id].sum()),
        tied,
        int(one),
        int(two),
    )


def mse(public, labels, scores, groups=None):
    """Conditional on a random trial, average errors over its representatives."""
    sizes = public.sizes
    counts = _counts(public)
    loss = np.square(scores - labels / np.repeat(sizes, counts))
    means = np.add.reduceat(loss, public.offsets[:-1]) / counts
    if groups is None:
        return float((means @ sizes) / sizes.sum())
    return [float(np.average(means[j], weights=sizes[j])) for j in groups]


@dataclass(frozen=True)
class Fitted:
    arm: Arm
    seed: int
    proposals: np.ndarray
    diagnostics: Diagnostics | None
    failed: bool

    @property
    def number(self):
        return 100 * int(self.arm) + self.seed


def fit_score(training, public, arm, seed, directory):
    """The scoring boundary. No audit type, labels or branch records are accepted for inference."""
    choices = np.zeros((len(public.x), 4), dtype=np.uint32)
    try:
        model = fit(training, arm, seed)
        scores = model.score_catalogue(public.x, public.u, public.offsets)
        quantize(
            scores
        )  # Reject a failure anywhere before selecting even the first state.
    except FloatingPointError as exc:
        print(
            f"Numerical failure for {arm.name} seed {seed}, using Progress. {exc}",
            flush=True,
        )
        return Fitted(arm, seed, choices, None, True)
    for i, (a, b) in enumerate(zip(public.offsets, public.offsets[1:])):
        choices[i] = shortlist(public.info[a:b, 0], scores[a:b])
    item = Fitted(arm, seed, choices, model.diagnostics, False)
    model.export(directory / f"{item.number}.bin")
    np.save(directory / f"{item.number}.npy", scores, allow_pickle=False)
    return item


def _fit_group(models, base, fold):
    from .streams import read

    train_fold = 1 if fold == 1 else 2
    _, training = read(base / "teach.bin", 1, train_fold)
    public = read(base / "offer.bin", 2, fold)
    result = []
    for arm, seed in models:
        start = perf_counter()
        item = fit_score(training, public, arm, seed, base)
        result.append(item)
        print(
            f"{arm.name} seed {seed} scored {len(public.x)} states "
            f"in {perf_counter() - start:.2f} s",
            flush=True,
        )
    return result


def _fit_all(base, fold, jobs):
    # Workers read the common inputs once each. No held-out audit exists here.
    if jobs == 1:
        result = _fit_group(MODELS, base, fold)
    else:
        with ProcessPoolExecutor(max_workers=jobs) as pool:
            groups = [
                pool.submit(_fit_group, MODELS[i::jobs], base, fold)
                for i in range(jobs)
            ]
            result = [item for future in groups for item in future.result()]
    result.sort(key=lambda v: v.number)
    if tuple((v.arm, v.seed) for v in result) != MODELS:
        raise ValueError("incomplete set of learned scores")
    np.save(
        base / "proposals.npy",
        np.stack([r.proposals for r in result]),
        allow_pickle=False,
    )
    return result


def _tsv(path, header, rows):
    with path.open("w", newline="", encoding="utf-8") as file:
        writer = csv.writer(file, delimiter="\t", lineterminator="\n")
        writer.writerow(header)
        for row in rows:
            writer.writerow(f"{v:.10g}" if isinstance(v, float) else v for v in row)


def _diagnostics(base, tables, fitted, public, labels):
    fields_in_fit = [f.name for f in fields(Diagnostics)]
    rows = []
    for item in fitted:
        detail = (
            astuple(item.diagnostics)
            if item.diagnostics
            else [None] * len(fields_in_fit)
        )
        errors = [None, None]
        if not item.failed and item.arm != Arm.RANKING:
            scores = np.load(
                base / f"{item.number}.npy", mmap_mode="r", allow_pickle=False
            )
            primary = public.keys[:, 1] < 3
            errors = mse(public, labels, scores, (primary, ~primary))
        rows.append(
            (
                int(item.arm),
                item.arm.name,
                item.seed,
                int(item.failed),
                *detail,
                *errors,
            )
        )
    _tsv(
        tables / "diagnostics.tsv",
        [
            "method",
            "name",
            "seed",
            "failed",
            *fields_in_fit,
            "primary_mse",
            "extra_mse",
        ],
        rows,
    )


def _support(tables, fold, public, audit):
    labels = audit.outcomes[:, 0]
    sizes = public.sizes
    counts = _counts(public)
    best = np.maximum.reduceat(labels, public.offsets[:-1])
    zero = np.zeros(5, dtype=np.int64)
    rows = []
    for h in range(5):
        group = public.keys[:, 1] == h
        pieces = sizes[group]
        zero[h] = pieces[best[group] == 0].sum()
        rows.append(
            (
                h,
                int(group.sum()),
                int(pieces.sum()),
                int(zero[h]),
                int(best[group].sum()),
                int(counts[group].sum()),
                int(counts[group] @ pieces),
            )
        )
    verify_counts(fold, zero)
    _tsv(
        tables / "support.tsv",
        [
            "history",
            "states",
            "pieces",
            "zero_mass",
            "best_declarations",
            "openings",
            "body_replays",
        ],
        rows,
    )
    tight = (public.keys[:, 0] % 5 == 0) & (public.keys[:, 1] < 3)
    if np.any(np.maximum.reduceat(audit.outcomes[:, 1], public.offsets[:-1])[tight]):
        raise ValueError("unexpected physical completion on unresolved tight B")
    summary = conflicts(public, labels)
    _tsv(
        tables / "collisions.tsv",
        [f.name for f in fields(Collisions)],
        [astuple(summary)],
    )
    print(
        f"{len(sizes):,} states, {int(sizes.sum()):,} pieces, "
        f"{int(counts.sum()):,} first choices, {int(counts @ sizes):,} forced replays",
        flush=True,
    )


def change_counts(sizes, proposed, winners, declared):
    """Trial mass of changed rankings, sets, winners and outcomes, then net gains."""
    choices = np.any(
        np.sort(proposed[:, 0], axis=1) != np.sort(proposed[:, 1], axis=1), axis=1
    )
    delta = declared[:, 1].astype(np.int64) - declared[:, 0].astype(np.int64)

    def mass(mask):
        return int(sizes[mask].sum())

    return (
        int(sizes.sum()),
        mass(proposed[:, 0, 0] != proposed[:, 1, 0]),
        mass(choices),
        mass(winners[:, 0] != winners[:, 1]),
        mass(delta > 0),
        mass(delta < 0),
        int(delta.sum()),
    )


def _changes(tables, public, values, shortlists, winners, facts):
    rows = []
    sizes = public.sizes
    for stratum, population in enumerate(
        (public.keys[:, 1] < 3, public.keys[:, 1] >= 3)
    ):
        for group, mask in enumerate(
            (
                population,
                population & (sizes == 1),
                population & (sizes > 1),
                population & (facts[:, 4] > 0),
            )
        ):
            if not np.any(mask):
                continue
            for seed in SEEDS:
                joint = 8 + MODELS.index((Arm.JOINT, seed))
                for arm in Arm:
                    if arm == Arm.JOINT:
                        continue
                    cols = [8 + MODELS.index((arm, seed)), joint]
                    measurements = change_counts(
                        sizes[mask],
                        shortlists[mask][:, cols],
                        winners[mask][:, cols],
                        values[mask, 1, :, 0][:, cols],
                    )
                    rows.append(
                        (stratum, group, seed, int(arm), arm.name, *measurements)
                    )
    _tsv(
        tables / "ordering.tsv",
        [
            "stratum",
            "group",
            "seed",
            "method",
            "reference",
            "trials",
            "first_changed",
            "set_changed",
            "action_changed",
            "joint_better_mass",
            "joint_worse_mass",
            "extra_declarations",
        ],
        rows,
    )


def _decisions(base, tables, fold, fitted):
    from .report import write
    from .streams import read

    public = read(base / "offer.bin", 2, fold)
    again, audit = read(base / "audit.bin", 3, fold)
    compare_public(public, again)
    del again
    _support(tables, fold, public, audit)
    _diagnostics(base, tables, fitted, public, audit.outcomes[:, 0])
    full = read(base / "full.bin", 5, fold)
    live = read(base / "play.bin", 4, fold) if not fitted[LIVE].failed else None
    values = np.empty((len(public.keys), 3, 45, 10))
    facts = np.empty((len(public.keys), 7), dtype=np.int64)
    failures = np.array([item.failed for item in fitted]).reshape(len(Arm), len(SEEDS))
    ordered = np.load(base / "proposals.npy", mmap_mode="r", allow_pickle=False)
    sizes = public.sizes
    examples = []
    shortlists = np.empty((len(public.keys), 43, 2), dtype=np.uint32)
    winners = np.empty((len(public.keys), 45), dtype=np.uint32)
    # Exact first-action effects and remaining calculations never re-enter fitting.
    for i, (start, end) in enumerate(zip(public.offsets, public.offsets[1:])):
        key = public.keys[i]
        info = public.info[start:end]
        rows = audit.outcomes[start:end]
        work, optional, raw, dual, cert, dual_scans, cert_scans = map(
            int, audit.meta[i]
        )
        stop = work, optional
        result = assess(
            int(sizes[i]),
            int(2 * public.x[i, 4]),
            info,
            dual,
            cert,
            stop,
            rows[:, :8],
            ordered[:, i],
        )
        values[i] = result.values
        shortlists[i] = result.proposals[:, :2]
        winners[i] = result.winners[1]
        facts[i] = (
            end - start,
            raw,
            dual_scans,
            cert_scans,
            info[:, 3].max() > 0,
            len(np.unique(rows[:, 0])),
            rows[:, 6].sum(),
        )
        check_pass(full[i], key, info, rows, stop, result, None)
        if live is not None:
            check_pass(live[i], key, info, rows, stop, result, 8 + LIVE)
        candidates = [1, 4, 5, 8, 8 + LIVE, 8 + MODELS.index((Arm.RAW, 11)), 43]
        if result.values[1, 43, 0] > 0 and np.ptp(result.values[1, candidates, 0]) > 0:
            row = [*key, int(sizes[i])]
            for idx in candidates:
                row.extend([result.winners[1, idx], int(result.values[1, idx, 0])])
            examples.append(row)
    methods = ["progress", "probe", "information", "direct", "joint", "raw", "full"]
    _tsv(
        tables / "disagreements.tsv",
        [
            "goal",
            "history",
            "mask",
            "size",
            *(m + suffix for m in methods for suffix in ("_code", "_declared")),
        ],
        examples,
    )
    _changes(tables, public, values, shortlists, winners, facts)
    decision = write(tables, public.keys, values, facts, failures, 0)
    print(
        f"All {len(full):,} full trees checked. "
        f"Restricted checks {0 if live is None else len(live):,}. "
        f"Promotion {bool(decision)}.",
        flush=True,
    )


def _native(executable, mode, fold, base, *args):
    with (base / (mode + ".bin")).open("wb") as target:
        subprocess.run(
            [executable, mode, ("small", "fit", "test")[fold - 1], *args],
            stdout=target,
            check=True,
        )


def training_check(base, tables, fold=2):
    from .streams import read

    if fold not in (1, 2):
        raise ValueError("only fitting goals have a teacher")
    data, training = read(base / "teach.bin", 1, fold)
    public, audit = read(base / "audit.bin", 3, fold)
    compare_public(data, public)
    if not np.array_equal(training.declarations, audit.outcomes[:, 0]):
        raise ValueError("teacher labels disagree with replay")
    if not np.array_equal(np.diff(training.branches), audit.outcomes[:, 6]):
        raise ValueError("teacher and audit disagree on the number of branches")
    columns = np.flatnonzero(np.ptp(data.x, axis=0) == 0)
    print(f"Constant root coordinates {columns.tolist()}", flush=True)
    _support(tables, fold, public, audit)


def run(executable, base, tables, fold, jobs):
    """Use a fresh working directory, including when repeating an old run."""
    tables.mkdir(parents=True, exist_ok=True)
    _native(executable, "teach", 1 if fold == 1 else 2, base)
    if fold == 2:
        _native(executable, "audit", fold, base)
        training_check(base, tables)
        return
    _native(executable, "offer", fold, base)
    fitted = _fit_all(base, fold, jobs)
    if not fitted[LIVE].failed:
        _native(executable, "play", fold, base, base / f"{fitted[LIVE].number}.bin")
    _native(executable, "full", fold, base)
    _native(executable, "audit", fold, base)
    _decisions(base, tables, fold, fitted)
