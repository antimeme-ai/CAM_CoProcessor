"""Diagnose already scored Marks predictions. All payments come from the fixed J table."""

import argparse
from concurrent.futures import ProcessPoolExecutor
from dataclasses import dataclass, field
from pathlib import Path
from time import perf_counter

import numpy as np

from scripts.advance.data import MEMBER, locate, require, same, table

from . import (
    calibration,
    consequences,
    contact,
    fidelity,
    intervene,
    reach,
    records,
    score,
)
from .forecast import Answer, Questions, comparison, frozen
from .grids import make
from .intervene import Mode, Variant
from .material import tsv
from .train import Deployment
from .value import ACTIVE, BASE


@dataclass(frozen=True)
class Study:
    batch: object
    q: Questions
    truth: intervene.Decision
    j: np.ndarray
    exposure: reach.Weights
    novel: fidelity.Novelty
    direct: np.ndarray
    short: np.ndarray


@dataclass(frozen=True)
class Task:
    label: int
    answer: Answer
    entry: Deployment | None


def affected(q, t, u):
    """Does a support's search space ask for any off-table continuation?

    Require all predicted members to allow the opening. The group containing
    the missing query must still require work. Count once per search, even if
    another member would independently block the follow-up.
    """
    possible = (u[..., 2] == 255).any(axis=-1)
    n = len(q.index)
    result = np.zeros((n, 21), bool)
    if not possible.any():
        return result
    slot = np.arange(112) // 16
    first = t[q.index]
    allowed = (
        first[:, :, np.arange(112), 10 + slot]
        <= q.caps[:, np.arange(8) // 4][:, :, slot]
    )
    done = (first[..., :2] >= q.needs[:, None, None]).all(axis=-1)
    y = first[:, :, np.arange(112), 3 + slot]
    for k, members in enumerate(MEMBER):
        prior = np.flatnonzero(members)
        common = allowed[:, prior].all(axis=1)
        for h in prior:
            need = possible[q.index, h] & common
            if need.any():
                shared = y[:, prior] == y[:, h : h + 1]
                live = (shared & ~done[:, prior]).any(axis=1)
                result[:, k] |= (need & live).any(axis=1)
    return result


@dataclass
class Output:
    label: int
    changes: list = field(default_factory=list)
    first: list = field(default_factory=list)
    last: list = field(default_factory=list)
    prior: list = field(default_factory=list)
    swaps: list = field(default_factory=list)
    donors: list = field(default_factory=list)
    permission: list = field(default_factory=list)
    decisions: list = field(default_factory=list)
    partial: list = field(default_factory=list)
    seconds: float = 0.0


def _permission(study, answer):
    s = study
    q = s.q
    report = consequences.counts(
        answer.t, answer.u, s.truth.t, s.truth.u, q.caps, q.needs, q.index
    )
    w = study.exposure
    same(
        report.n[1],
        [
            w.totals[:, 2].sum(),
            w.individual.sum(),
            w.admitted.sum(),
            w.reachable.sum(),
            w.before.sum() * 112,
        ],
        "different second populations",
    )
    same(
        report.n[0, 1:4],
        [w.single_first.sum(), w.first.sum(), w.first.sum()],
        "different first populations",
    )
    return [
        (
            step + 1,
            access,
            *(getattr(report, name)[step, access] for name in consequences.FIELDS),
        )
        for step in (0, 1)
        for access in range(5)
    ]


def _summaries(study, decision, base):
    delta = intervene.changes(base, decision, study.truth, study.j).rows()
    groups = study.batch.group
    for balanced in (0, 1):
        w = score.mass(groups, balanced)
        weighted = intervene.compare(delta, w)
        for group, where in score._members(groups):
            yield balanced, group, int(w[where].sum()), *weighted[where].sum(axis=0)


def _verify_exchange(v, t, base):
    """Check donor identities independently of the model, even on constant predictions."""
    if v.mode not in (Mode.ROTATE, Mode.EQUAL):
        require(v.donor is None, "unexpected memory assignment")
        return
    same(v.t, base.t, "changed first marks during exchange")
    require(v.donor is not None and v.donor.dtype.kind in "iu", "missing assignment")
    if v.mode == Mode.ROTATE:
        target = np.broadcast_to(np.roll(np.arange(112), -16), t.shape[:-1])
    else:
        target = np.empty(t.shape[:-1], dtype=np.int64)
        for i, k in np.ndindex(t.shape[:2]):
            by_mark = {}
            for f, mark in enumerate(t[i, k]):
                by_mark.setdefault((f // 16, *mark), []).append(f)
            for cuts in by_mark.values():
                target[i, k, cuts] = cuts[1:] + cuts[:1]
    same(v.donor, target, "wrong donor")
    index = (np.arange(len(t))[:, None, None], np.arange(8)[:, None], target)
    same(base.u[index], v.u, "exchanged continuation")


def _record(result, s, v, current, base):
    _verify_exchange(v, s.truth.t, base)
    q = s.q
    result.changes.extend((v.mode, *row) for row in _summaries(s, current, base))
    result.first.extend(
        (v.mode, *row) for row in fidelity.first(q.bits, v.t, s.truth.t, s.exposure)
    )
    counts = fidelity.last(q.bits, v.t, v.u, s.truth.u, s.exposure, s.novel)
    result.last.extend((v.mode, *row) for row in counts.reshape(-1, counts.shape[-1]))
    result.prior.extend((v.mode, *row) for row in intervene.support(current, s.truth))
    if v.donor is not None:
        z = fidelity.swap(
            v.donor, s.truth.t, s.truth.u, base.t, base.u, v.u, s.exposure
        )
        if v.mode == Mode.EQUAL:
            # At fixed slot and true T a donor permutation preserves the
            # unweighted error count. Eligibility can still differ by request.
            same(
                z[[0, 2, 3], 4],
                z[[0, 2, 3], 5],
                "equal-mark permutation changed raw errors",
            )
        result.swaps.extend((v.mode, *row) for row in z)
        counts = fidelity.donors(v.donor, s.truth.t, s.truth.u, base.u, s.exposure, z)
        result.donors.extend((v.mode, *row) for row in counts)
    result.decisions.append((v.mode, current.codes, current.plans.count))


def _holes(s, before, after):
    a = before.plans
    b = after.plans
    missing = affected(s.q, before.t, before.u)
    require((a.count <= b.count).all(), "replacement decreased a partial maximum")
    changed = (a.rows != b.rows).any(axis=2)
    require(not changed[~missing].any(), "translated a search with no missing proposal")
    v = intervene.changes(before, after, s.truth, s.j)
    return (
        len(missing),
        int((before.u[..., 2] == 255).sum()),
        int(missing.sum()),
        int(missing.any(axis=1).sum()),
        int(changed.sum()),
        int(v.counts.sum()),
        int(v.vectors.sum()),
        int(v.switched.sum()),
        int(v.gain.sum()),
        int(v.loss.sum()),
    )


def _variants(s, task, free):
    if task.label == 11:
        altered = []
        for flag in ["forget_endpoint", "forget_minimum"]:
            t, u = contact.calibrated(s.q.bits, s.direct, **{flag: True})
            altered.append(Variant(Mode.ORIGINAL, t, u))
        yield from intervene.erasures(s.truth, *altered, s.novel)
    elif task.entry is not None:
        from . import neural

        neural.torch.set_num_threads(1)
        model = neural.load(task.entry.path)
        require(
            isinstance(model, neural.Dynamics) and model.arm == task.entry.source,
            "wrong physical model",
        )
        t, u = neural.predict(model, s.q.bits)
        same(t, free.t, "changed first forecast")
        same(u, free.u, "changed terminal forecast")
        yield from intervene.alternatives(
            model, s.q, s.truth, free, s.novel.rare, s.direct, s.short
        )


def evaluate(s, task):
    """Retain the original and change one part of the predicted history at a time."""
    start = perf_counter()
    a = task.answer
    result = Output(task.label)
    original = intervene.decide(s.q, a.t, a.u, s.truth, central=task.label == 8)
    same(a.codes, original.codes, "issued price")
    same(a.counts, original.plans.count, "issued forecast")
    _record(result, s, Variant(Mode.ORIGINAL, a.t, a.u), original, s.truth)
    result.permission = _permission(s, a)
    for v in _variants(s, task, original):
        current = intervene.decide(
            s.q, v.t, v.u, s.truth, missing=v.mode == Mode.UNAVAILABLE
        )
        _record(result, s, v, current, original)
        if v.mode == Mode.UNAVAILABLE:
            partial = current
        if v.mode == Mode.TRANSLATE:
            result.partial.append(_holes(s, partial, current))
    result.seconds = perf_counter() - start
    return result


def write(out, results, s):
    out.mkdir(exist_ok=False, parents=True)
    results = sorted(results, key=lambda r: r.label)
    specs = (
        ("first", "mode " + fidelity.FIRST),
        ("last", "mode " + fidelity.LAST),
        ("swaps", "mode " + fidelity.SWAP),
        ("donors", "mode " + fidelity.DONORS),
        ("prior", "mode " + intervene.SUPPORT),
        ("permission", "step access " + " ".join(consequences.FIELDS)),
        (
            "partial",
            "drawings missing affected_searches affected_drawings changed counts vectors switched gain loss",
        ),
        ("changes", "mode weight group mass " + intervene.CHANGE),
    )
    for fieldname, header in specs:

        def rows(fieldname=fieldname, header=header):
            for r in results:
                for row in getattr(r, fieldname):
                    require(
                        len(row) == len(header.split()), "incorrect diagnostic width"
                    )
                    yield r.label, *row

        tsv(out / f"{fieldname}.tsv", "method " + header, rows())
    tsv(out / "timing.tsv", "method seconds", ((r.label, r.seconds) for r in results))
    keys, codes, d = zip(
        *[
            ((r.label, mode), choice, counts)
            for r in results
            for mode, choice, counts in r.decisions
        ],
        strict=True,
    )
    with (out / "decisions.npz").open("xb") as f:
        np.savez_compressed(
            f,
            s.batch.ids.astype("<u4"),
            np.asarray(keys, "<u2"),
            np.asarray(codes, "u1"),
            np.asarray(d, "u1"),
        )


def verify_jobs(folder, ids, j):
    digest = records.work_digest(ids, j)
    require(
        (folder / "work.sha256").read_text(encoding="ascii").strip() == digest,
        "different work",
    )
    with np.load(folder / "decisions.npz", allow_pickle=False) as archive:
        same(archive["arr_0"], ids, "different job order")
        paths, pred, counts = (archive[f"arr_{i}"] for i in [1, 2, 3])
    require(
        paths.shape == (len(pred), 2)
        and len(np.unique(paths, axis=0)) == len(pred)
        and pred.shape == (len(paths), len(ids))
        and counts.shape == (*pred.shape, 21),
        "different diagnostic questions",
    )
    same(
        intervene.codes(intervene.matrix_scores(counts.reshape(-1, 21))).reshape(
            pred.shape
        ),
        pred,
        "different prices",
    )
    rows = np.genfromtxt(
        folder / "changes.tsv", names=True, dtype=None, encoding="ascii"
    )
    panel = rows[(rows["weight"] == 0) & (rows["group"] == -1)]
    same(
        np.column_stack((panel["method"], panel["mode"])),
        paths,
        "different diagnostic roster",
    )
    same(
        panel["earned"],
        j[np.arange(len(ids)), locate(ACTIVE, pred)].sum(axis=1),
        "different diagnostic totals",
    )


_CONTEXT = None


def _prepare(s):
    global _CONTEXT
    _CONTEXT = s


def _one(task):
    return evaluate(_CONTEXT, task)


def process(s, tasks, out, workers):
    from multiprocessing import get_context

    require(1 <= workers <= 64 and len(tasks) > 0, "worker count and diagnostic roster")
    result = []
    if workers == 1:
        for t in tasks:
            result.append(evaluate(s, t))
            print("audited", t.label, round(result[-1].seconds, 3), flush=True)
    else:
        with ProcessPoolExecutor(
            max_workers=workers,
            mp_context=get_context("spawn"),
            initializer=_prepare,
            initargs=(s,),
        ) as pool:
            for r in pool.map(_one, tasks):
                print("audited", r.label, round(r.seconds, 3), flush=True)
                result.append(r)
    write(out, result, s)
    (out / "work.sha256").write_text(
        records.work_digest(s.batch.ids, s.j) + "\n", encoding="ascii"
    )
    verify_jobs(out, s.batch.ids, s.j)


def load_j(folder, ids):
    raw = table(folder / "values.tsv", 19).reshape(len(ids), 7, 19)
    same(raw[:, :, 0], np.repeat(ids[:, None], 7, axis=1), "different B order")
    same(raw[:, :, 1], np.broadcast_to(ACTIVE, (len(ids), 7)), "different price order")
    same(raw[:, :, 2], raw[:, :, 5] + raw[:, :, 11], "different paid prices")
    verify = (folder / "work.sha256").read_text(encoding="ascii").strip()
    require(verify == records.work_digest(ids, raw[:, :, 2]), "different work")
    return raw[:, :, 2]


def _cross_check(folder, batch, forecast, j):
    totals = np.genfromtxt(
        folder / "scores.tsv", names=True, dtype=None, encoding="ascii"
    )
    whole = totals[totals["group"] == -1]
    values = j[np.arange(len(j)), locate(ACTIVE, forecast)]
    for i in (0, 1):
        chosen = whole[whole["weight"] == i]
        same(
            chosen["total"][np.isin(chosen["method"], np.arange(15, 23), invert=True)],
            values @ score.mass(batch.group, i),
            "different scored prices",
        )


def _match_profiles(panel, novel, release, q, global_ids):
    if panel == 1:
        require(
            (~novel.rare | novel.combo).all() and (~novel.combo | novel.pair).all(),
            "novelty nesting",
        )
        same(
            [
                novel.pair.sum(),
                novel.combo.sum(),
                novel.rare.sum(),
                novel.indexed.sum(),
            ],
            [398, 250, 48, 60],
            "unseen contacts",
        )
        _, ix = np.unique(q.index, return_index=True)
        identifiers = global_ids[ix]
        same(identifiers[q.index], global_ids, "split matrix")
        require(len(np.unique(identifiers)) == 14, "reused matrix")
        m, r, f, g = np.where(novel.rare)
        address = np.column_stack(
            (identifiers[m], r + 1, f, g, novel.pattern[novel.rare])
        )
        same(
            np.unique(novel.pattern[novel.rare], return_counts=True),
            [[14, 50, 51], [24, 12, 12]],
            "unfamiliar patterns",
        )
        saved = table(release / "references/missing.tsv", 6)
        reference = table(release / "inputs/unseen.tsv", 7)
        same(np.unique(address, axis=0), reference[:, :5], "different repair addresses")
        require(len(saved) == len(reference) == 48, "missing repair addresses")
        same(
            np.unique(saved[:, :5], axis=0),
            reference[:, :5],
            "different rare occurrences",
        )
        same(
            np.unique(saved[:, 4:], axis=0),
            [[14, 6], [50, 18], [51, 19]],
            "different fallback",
        )
    else:
        require(
            not (novel.pair | novel.rare | novel.combo | novel.indexed).any(),
            "unfamiliar shape matrices",
        )
    require(len(q.bits) == (14 if panel == 1 else 3), "wrong geometric population")


def _fractional(group, subset, small, full, folder):
    """Support regression is a decision alternative. Preserve its fractional units."""
    from scripts.advance.data import SIZE

    rows = []
    for label, a in zip(group.labels, group.answers, strict=True):
        if a.counts is None:
            continue
        v = a.counts[subset].astype(np.int64)
        singleton = v[:, SIZE == 1]
        bad = singleton @ MEMBER.T < v
        for library, exact in enumerate([small, full], 1):
            delta = v - a.scale * exact.astype(np.int64)
            rows.append(
                (
                    label,
                    library,
                    a.scale,
                    len(v),
                    len(v) * 21,
                    (delta != 0).sum(),
                    (delta != 0).any(1).sum(),
                    np.maximum(delta, 0).sum(),
                    np.maximum(-delta, 0).sum(),
                    bad.sum(),
                    bad.any(axis=1).sum(),
                )
            )
    tsv(
        folder / "fractions.tsv",
        "method reference scale drawings supports errors vectors over under negative rows",
        rows,
    )


def diagnose(base, assessment, out, workers, threads):
    out.mkdir(exist_ok=False, parents=True)
    registered = comparison()
    q, group = records.released(registered, base, threads)
    full = table(assessment / "support.tsv", 22)
    same(full[:, 0], registered.ids, "different assessment drawings")
    same(full[:, 1:], group.answer(13).counts, "different physical assessment")
    admissions = table(assessment / "admissions.tsv", 16)
    same(
        admissions[:, :2],
        np.column_stack((registered.ids, registered.panel)),
        "misaligned access",
    )
    all_drawings = make()
    fit = Questions(all_drawings.grid[all_drawings.fold == 1])
    direct = calibration.load(base / "calibration")
    short = calibration.load(base / "calibration", short=True)
    entries = frozen(base / "deploy")
    for number in [1, 2]:
        start = perf_counter()
        subset = registered.panel == number
        b = registered.take(subset)
        here = Questions(b.grid)
        matrices = np.unique(q.index[subset])
        same(q.bits[matrices], here.bits, "matrix alignment")
        same(q.index[subset], matrices[here.index], "different mark address")
        t, u = contact.calibrated(here.bits, direct)
        truth = intervene.decide(here, t, u, workers=threads)
        a = group.answer(11)
        same(a.t[matrices], t, "first marks changed")
        same(a.u[matrices], u, "terminal marks changed")
        same(a.counts[subset], truth.plans.count, "different calibrated counts")
        exposure = reach.weights(t, u, here.caps, here.needs, here.index)
        same(
            exposure.totals,
            admissions[subset, 9:],
            "admission mismatch on actual bands",
        )
        novel = fidelity.contrasts(fit.bits, here.bits)
        _match_profiles(number, novel, base, here, b.matrix)
        folder = assessment / str(number)
        j = load_j(folder, b.ids)
        _cross_check(folder, b, group.codes[:, subset], j)
        study = Study(b, here, truth, j, exposure, novel, direct, short)
        tasks = []
        for label, a in zip(group.labels, group.answers, strict=True):
            if a.t is None:
                continue
            entry = None
            if label > 100:
                entry = next(e for e in entries if 100 * e.arm + e.seed == label)
            part = Answer(
                a.scores[subset], a.counts[subset], 1, a.t[matrices], a.u[matrices]
            )
            tasks.append(Task(label, part, entry))
        dest = out / str(number)
        process(study, tasks, dest, workers)
        _fractional(group, subset, truth.plans.count, full[subset, 1:], dest)
        print("panel", number, "seconds", round(perf_counter() - start, 3), flush=True)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("assessment", type=Path)
    parser.add_argument("output", type=Path)
    parser.add_argument("--release", type=Path, default=BASE / "marks")
    parser.add_argument("--workers", type=int, default=1)
    parser.add_argument("--threads", type=int, default=1)
    args = parser.parse_args()
    diagnose(args.release, args.assessment, args.output, args.workers, args.threads)


if __name__ == "__main__":
    main()
