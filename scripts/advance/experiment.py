"""Three-bit forecast study. Preparing and tuning never load comparison outcomes."""

import shutil
import time
from concurrent.futures import ProcessPoolExecutor, as_completed
from multiprocessing import get_context
from pathlib import Path

import numpy as np

from .data import Bank, Fold, Goals, require, same
from .fit import (
    Bundle,
    FitData,
    arrays,
    choose,
    extra_grid,
    main_grid,
    matched_steps,
    predictive_grid,
    select_setting,
    train,
    write,
)
from .footprints import features, rule
from .network import Arm, edits
from .prices import (
    PUBLISHED,
    Projection,
    Rows,
    dictionary,
    targets,
)
from .questions import generate


class Timings:
    def __init__(self):
        self.rows = []
        self.reset()

    def reset(self):
        self.t0 = time.perf_counter(), time.process_time()

    def end(self, code, units):
        elapsed = time.perf_counter() - self.t0[0], time.process_time() - self.t0[1]
        self.rows.append((code, units, *elapsed))
        self.reset()

    def save(self, path):
        write(path, "step count wall cpu", self.rows)


def save_dictionary(path, d, fit, tune):
    """Report each real assignment as well as the best code under current means."""
    groups = [d.seven, d.independent, d.nested]
    schedule = []
    numbers = []
    assignments = []
    for i, f in enumerate(groups, 1):
        for j, s in enumerate(f.log):
            schedule.append((i, j, s.active, s.assigned, s.best, s.changes, s.ties))
        for stage, r in enumerate((f.initial, f.rows)):
            numbers.extend((i, stage, k, n, *r.h[k]) for k, n in enumerate(r.n))
        assignments.extend((i, b, c) for b, c in zip(fit.b_ids, f.assign, strict=True))
    write(
        path / "iterations.tsv",
        "start pass active assigned best changes ties",
        schedule,
    )
    write(
        path / "rows.tsv",
        "start stage code n joint L12 L17 L34 L68 L102 L136 L192 L196 L204 L238 L255",
        numbers,
    )
    write(path / "assignments.tsv", "start goal code", assignments)
    bounds = []
    for j, b in enumerate((fit, tune), 1):
        constant = len(b.menu.ids) * int(b.k.sum())
        for i, row in enumerate(
            (
                Rows.mean(fit.loss),
                Rows.mean(b.loss),
                PUBLISHED,
                d.rule,
                d.seven.rows,
                d.independent.rows,
                d.nested.rows,
            ),
            1,
        ):
            s = Projection(b.menu, row).scores(b.loss)
            best = s.max(axis=1)
            ties = np.count_nonzero((s == best[:, None]).sum(axis=1) > 1)
            bounds.append(
                (
                    j,
                    i,
                    int(row.active.sum()),
                    constant,
                    int(best.sum()) + constant,
                    ties,
                )
            )
        exact = b.menu.values(b.loss)
        bounds.append((j, 8, 0, constant, int(exact.sum()) + constant, 0))
    write(path / "bounds.tsv", "fold table active reference total ties", bounds)


def prepare(base, output):
    output = Path(output)
    output.mkdir()
    (output / "deploy").mkdir()
    (output / "runs").mkdir()
    timing = Timings()
    goals = Goals(base)
    f = Bank(base, goals, Fold.FIT)
    t = Bank(base, goals, Fold.TUNE)
    timing.end(1, len(f.b_ids) + len(t.b_ids))
    bands = goals.bands(f.b_ids)
    meta = goals.meta(f.b_ids)
    same(meta[:, 7], np.tile(np.arange(4), len(f.b_ids) // 4), "fitting order")
    same(meta[:, 8], np.repeat(f.b_ids[::4], 4), "siblings")
    old = rule(bands)
    timing.end(2, len(bands))
    desc = features(bands)
    timing.end(3, len(bands))
    d = dictionary(f.menu, f.loss, old)
    rows = d.eight.rows
    p = Projection(f.menu, rows)
    score = p.scores(f.loss)
    normalized, rms = targets(score, p.active)
    active = np.flatnonzero(p.active)
    default = int(active[score[:, active].sum(axis=0).argmax()])
    bundle = Bundle(
        rows, d.seven.rows, d.rule, p.c, p.u, bands, f.loss, desc, edits(bands), default
    )
    same(
        p.select(Rows.single(f.loss)), bundle.project(Rows.single(f.loss)), "projection"
    )
    timing.end(4, len(f.b_ids))
    save_dictionary(output, d, f, t)
    write(
        output / "decision.tsv",
        "start fallback rms",
        [(3 if d.eight is d.nested else 2, default, rms)],
    )
    actual = Projection(t.menu, rows).scores(t.loss)
    actual[:, active] += len(t.menu.ids) * t.k[:, None]
    timing.end(5, len(t.b_ids))
    q = generate(bands)
    timing.end(6, len(q.pair))
    fit = FitData(bundle, q, normalized, meta[:, 2:4], goals.bands(t.b_ids), actual)
    fit.save(output)
    write(
        output / "draws.tsv",
        "b1 b2 mask u w depth v tests admit0 reject0 done0 admit1 reject1 done1",
        np.column_stack((f.b_ids[q.pair], q.settings, q.counts)),
    )
    timing.end(7, len(bands))
    timing.save(output / "preparation.tsv")


def report_round(base, reports, j):
    write(
        base / f"round{j}.tsv",
        "run arm seed ranking rate aux steps total failed cpu wall inference_cpu inference_wall",
        (r.row() for r in sorted(reports, key=lambda r: r.setting.id)),
    )


def selected(results):
    choices = {a: select_setting(results, a).key for a in Arm}
    return sorted(
        [r for r in results if r.setting.key == choices[r.setting.arm]],
        key=lambda r: r.setting.model,
    )


def check_prefix(a, b, steps):
    first = np.load(a / "curve.npy", allow_pickle=False)
    require(len(first) == steps, "incomplete first trajectory")
    same(
        first,
        np.load(b / "curve.npy", allow_pickle=False)[:steps],
        "continuation changed the direct trajectory",
    )


def freeze(path, final):
    """A run directory has no implicit role in inference. Copy only selected students."""
    out = path / "deploy"
    schedule = []
    for r in final:
        s = r.setting
        if not r.failed:
            source = path / "runs" / str(s.id) / "student.npz"
            mats = arrays(source)
            require(
                len(mats) == 4 and all(np.isfinite(m).all() for m in mats),
                "invalid student",
            )
            shutil.copyfile(source, out / f"{s.model}.npz")
        schedule.append(
            (s.model, s.arm, s.seed, s.id, s.ranking, s.rate, s.aux, s.steps, r.failed)
        )
    write(
        out / "selected.tsv",
        "model arm seed run ranking rate aux steps failed",
        schedule,
    )


def verify_round(base, final):
    saved = FitData.load(base)
    for r in final:
        s = r.setting
        params = None if r.failed else arrays(base / "deploy" / f"{s.model}.npz")
        got = choose(saved.bundle, saved.tune, params, s.arm)
        expected = np.load(
            base / "runs" / str(s.id) / "messages.npy", allow_pickle=False
        )
        same(got, expected, "frozen tuning forecast")
        require(r.total == saved.actual[np.arange(len(got)), got].sum(), "tuning total")


def _worker(path):
    global _data
    _data = FitData.load(path)


def _run(path, setting):
    return train(_data, setting, path / "runs")


def learn(base, output, workers=1, steps=None):
    require(1 <= workers <= 256, "worker count")
    require(
        steps is None or steps >= 2400,
        "cost-matched direct must include all 2400 original updates",
    )
    output = Path(output)
    prepare(base, output)
    clock = time.perf_counter()
    outcomes = []
    with ProcessPoolExecutor(
        max_workers=workers,
        mp_context=get_context("spawn"),
        initializer=_worker,
        initargs=(output,),
    ) as pool:

        def evaluate(settings, j):
            runs = []
            calls = [pool.submit(_run, output, s) for s in settings]
            for future in as_completed(calls):
                record = future.result()
                runs.append(record)
                print(
                    j,
                    len(runs),
                    len(settings),
                    record.setting.id,
                    record.total,
                    int(record.failed),
                    round(record.cpu, 3),
                    flush=True,
                )
            outcomes.extend(runs)
            report_round(output, runs, j)

        evaluate(main_grid(), 1)
        direct = select_setting(outcomes, Arm.DIRECT)
        evaluate(predictive_grid(direct), 2)
        joint = select_setting(outcomes, Arm.JOINT)

        def times(setting):
            return [
                r.cpu
                for r in outcomes
                if r.setting.arm == setting.arm and r.setting.key == setting.key
            ]

        measured = matched_steps(times(direct), times(joint))
        used = measured if steps is None else steps
        write(output / "budget.tsv", "measured used", [(measured, used)])
        evaluate(extra_grid(direct, joint, used), 3)

    final = selected(outcomes)
    require(len(final) == 75 and len(outcomes) == 170, "unexpected fit count")
    for result in final:
        s = result.setting
        if s.arm == Arm.EXTENDED:
            initial = next(
                r
                for r in final
                if r.setting.arm == Arm.DIRECT and r.setting.seed == s.seed
            )
            if not (initial.failed or result.failed):
                check_prefix(
                    output / "runs" / str(initial.setting.id),
                    output / "runs" / str(s.id),
                    2400,
                )
    freeze(output, final)
    verify_round(output, final)
    report_round(output, final, 4)
    write(
        output / "finished.tsv",
        "workers wall cpu failed",
        [
            (
                workers,
                time.perf_counter() - clock,
                sum(r.cpu for r in outcomes),
                sum(r.failed for r in outcomes),
            )
        ],
    )
