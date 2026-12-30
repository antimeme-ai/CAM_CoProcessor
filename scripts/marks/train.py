"""Train the Marks predictors using only the two registered learning folds."""

import argparse
import os
import shutil
from dataclasses import dataclass
from hashlib import sha256
from math import ceil
from pathlib import Path
from statistics import median
from time import perf_counter

import numpy as np

from scripts.advance.data import locate, require, same, table

from .material import Marks, Samples, arrays, tsv
from .search import menu
from .value import ACTIVE, NoSpread, codes, matrix_scores, rounded

SEEDS = (11, 23, 37, 53, 71)
RATES = (1, 2, 3)
ETA = (0.0, 0.0003, 0.001, 0.003)
BASE = range(1, 11)
TIMED = range(11, 14)
SEQUENCE = (4900, 9800, 4900)
# Hash numerical contents only. This also distinguishes the two Samples roles.
SOURCES = (
    (
        "fit.npz",
        Samples,
        "efe7c571d8159bd9a3ae07bfba2f73475e2435d491efc242c9c03e10563d274f",
    ),
    (
        "tune.npz",
        Samples,
        "3bffa42a79a0bb21f324506ebf177423d62f93f0a6e87da7039fab0b5198db22",
    ),
    (
        "marks.npz",
        Marks,
        "ae37bea0665081ebeb0a2c9ba2e33be353f3d20c5cce8e852484820e1b9c4fce",
    ),
)


def prepared(root):
    data = []
    for name, kind, expected in SOURCES:
        numeric = arrays(root / name)
        digest = sha256()
        for a in numeric:
            digest.update(a.tobytes())
        require(
            digest.hexdigest() == expected,
            "training material differs from registered arrays",
        )
        data.append(kind(*numeric))
    fit, tune, marks = data
    same(fit.bits, marks.bits, "unpaired first and terminal targets")
    times = np.loadtxt(root / "preparation.tsv", skiprows=1)
    require(
        times.shape == (2, 7)
        and np.all(np.isfinite(times))
        and times.min() >= 0
        and times[0, 2] == times[1, 2],
        "preparation times",
    )
    same(times[:, 0], np.array([1, 2]), "preparation folds")
    # Include the once-only transcript read. Tuning counts and geometry
    # are common selection costs and play no role in the fit-time budget.
    read, geometry, contact, restricted, full = times[0, 2:]
    cost = np.zeros(11)
    cost[1:] = read + geometry
    cost[1:8] += contact
    cost[5:8] += restricted
    cost[8:] += full
    return fit, tune, marks, cost


def fixed(samples):
    return int(codes((samples.weights @ matrix_scores(samples.full))[None, :])[0])


@dataclass(frozen=True)
class Fit:
    arm: int
    source: int
    seed: int
    rate: int
    steps: int
    failed: int
    value: int
    setup: float
    elapsed: float
    finish: float
    capture: float
    target: float = 0.0
    tune: float = 0.0
    losses: tuple = ()
    constants: tuple = (0, 0)

    @property
    def key(self):
        return self.arm, self.source, self.seed, self.rate

    @property
    def overhead(self):
        return self.setup + self.finish + self.target


def _scores(results, arm, rate, seeds):
    matched = [f for f in results if f.arm == arm and f.rate == rate]
    require(
        sorted(f.seed for f in matched) == sorted(seeds),
        "duplicate or incomplete paired starts",
    )
    return sum(int(f.value) for f in matched)


def pick(results, arms, seeds=SEEDS, rates=RATES):
    return {
        arm: max(rates, key=lambda rate: (_scores(results, arm, rate, seeds), -rate))
        for arm in arms
    }


@dataclass(frozen=True)
class Budget:
    arm: int
    source: int
    steps: int
    overrun: bool
    goal: float
    overhead: float
    unit: float


def bill(f, results, cost):
    extra = 0.0
    if f.source in (1, 2, 3):
        (enc,) = [a for a in results if not a.arm and a.seed == f.seed]
        extra = enc.elapsed + enc.overhead
    return float(cost[f.source]) + extra + f.overhead


def lengths(results, chosen, cost, override=None, seeds=SEEDS, expected=None):
    """Match one independently prepared JEPA fit. Tuning remains a separate charge."""
    direct = max(
        range(5, 11), key=lambda arm: (_scores(results, arm, chosen[arm], seeds), -arm)
    )

    def winners(arm):
        return [r for r in results if r.arm == arm and r.rate == chosen[arm]]

    target = median(bill(r, results, cost) + r.elapsed for r in winners(1))
    if override is not None:
        require(
            len(override) == 3
            and all(isinstance(s, (int, np.integer)) and s >= 1 for s in override),
            "matched update counts",
        )
    if expected is not None:
        same(expected, [2, 4, direct], "different sources for matched lengths")
    answer = []
    for i, source in enumerate((2, 4, direct)):
        group = winners(source)
        header = median(bill(r, results, cost) for r in group)
        unit = median(r.elapsed / r.steps for r in group)
        failed = any(r.failed for r in group + winners(1))
        if failed:
            answer.append(Budget(11 + i, source, 1, True, target, header, 0.0))
            continue
        require(unit > 0, "zero measured update cost")
        steps = (
            max(1, ceil((target - header) / unit))
            if override is None
            else int(override[i])
        )
        answer.append(
            Budget(11 + i, source, steps, header + unit > target, target, header, unit)
        )
    return answer


def evaluate(model, samples, workers, device="cpu"):
    from . import neural as net

    if isinstance(model, net.Direct):
        out = net.predict_direct(model, samples.x, device)
        scores = (
            matrix_scores(rounded(out), 1024)
            if model.head == net.Head.FRACTIONS
            else out
        )
    else:
        t, u = net.predict(model, samples.bits, device)
        plans = menu(t, u, samples.caps, samples.needs, samples.index, threads=workers)
        scores = matrix_scores(plans.count)
    return codes(scores)


@dataclass(frozen=True)
class Deployment:
    arm: int
    source: int
    seed: int
    rate: int
    steps: int
    failed: int
    fallback: int
    path: Path


def _file(arm, seed):
    return f"{100 * arm + seed}.npz"


def deployments(folder, seeds=SEEDS):
    specs = table(folder / "models.tsv", 7)
    require(len(specs) == 13 * len(seeds) and len(seeds) > 0, "incomplete deployment")
    expected = {(arm, seed) for arm in (*BASE, *TIMED) for seed in seeds}
    for arm in (*BASE, *TIMED):
        config = specs[specs[:, 0] == arm][:, [1, 3, 4, 6]]
        require(
            len(config) == len(seeds) and np.all(config == config[:1]),
            "mixed configurations",
        )
    require(np.all(specs[:, 6] == specs[0, 6]), "different fixed fallback")
    entries = []
    keys = set()
    for x in specs:
        arm, source, seed, rate, steps, failed, fallback = map(int, x)
        dest = folder / _file(arm, seed)
        require(
            (arm, seed) not in keys
            and (arm in BASE or arm in TIMED)
            and source in BASE
            and rate in RATES
            and seed in SEEDS
            and steps > 0
            and failed in (0, 1)
            and fallback in ACTIVE
            and dest.exists() == (not failed),
            "invalid deployment",
        )
        require(
            (
                arm == source
                or (arm, source) in ((11, 2), (12, 4))
                or (arm == 13 and source >= 5)
            ),
            "source mismatch",
        )
        keys.add((arm, seed))
        entries.append(Deployment(*map(int, x), dest))
    require(keys == expected, "invalid model starts")
    return entries


def _directory(root, arm, rate):
    return root / "fits" / str(arm) / str(rate)


def _path(root, arm, seed, rate):
    return _directory(root, arm, rate) / _file(arm, seed)


def _loss_row(info):
    result = []
    for z in (info.first, info.last, info.mean):
        result.extend(z)
        result.extend([0.0] * (3 - len(z)))
    return tuple(result)


def _run(fit, tune, marks, encoder, root, workers, device, graph, fallback, settings):
    from . import neural as net

    arm, source, seed, rate, steps = settings
    path = _path(root, arm, seed, rate)
    path.parent.mkdir(parents=True, exist_ok=True)
    label_time = 0.0
    start = perf_counter()
    try:
        if source == 0:
            model, stat = net.fit_encoder(
                marks.bits, marks.t, marks.u, seed, device, steps, graph=graph
            )
        elif source < 5:
            if source <= 3 and encoder is None:
                raise FloatingPointError("failed encoder")
            model, stat = net.fit_dynamics(
                source,
                marks.bits,
                marks.t,
                marks.u,
                seed,
                ETA[rate],
                None if source == 4 else encoder,
                device,
                steps,
                graph=graph,
            )
        else:
            head = (source - 5) % 3 + 1
            targets = fit.direct(source >= 8, head)
            label_time = perf_counter() - start
            model, stat = net.fit_direct(
                head,
                fit.x,
                targets,
                fit.weights,
                seed,
                ETA[rate],
                device,
                steps,
                graph=graph,
            )
        net.save(path, model)
        saved = net.load(path)
        # Evaluation always returns to the fixed, single-threaded CPU path.
        begin = perf_counter()
        if arm:
            pred = evaluate(saved, tune, workers)
        else:
            pred = None
        seconds = perf_counter() - begin
        info = (
            stat.setup_seconds,
            stat.train_seconds,
            stat.finish_seconds,
            stat.graph_seconds,
            label_time,
            seconds,
            _loss_row(stat),
            stat.constants,
        )
        failed = 0
    except (NoSpread, FloatingPointError) as error:
        print("Numerical failure", settings, error, flush=True)
        failed = 1
        pred = np.full(len(tune.x), fallback) if arm else None
        info = (0.0, perf_counter() - start, 0.0, 0.0, 0.0, 0.0, (0.0,) * 9, (0, 0))
        saved = None
    objective = 0
    if pred is not None:
        full = matrix_scores(tune.full)
        values = full[np.arange(len(tune.x)), locate(ACTIVE, pred)]
        objective = int(tune.weights @ values)
        path.with_suffix(".u8").write_bytes(pred.astype(np.uint8).tobytes())
    row = Fit(arm, source, seed, rate, steps, failed, objective, *info)
    print(
        "fit",
        *row.key,
        "steps",
        steps,
        "weighted",
        objective,
        "seconds",
        round(row.elapsed + row.overhead, 3),
        flush=True,
    )
    return saved, row


def report(root, results, chosen, budgets, cost, fallback):
    selected = []
    output = root / "deploy"
    output.mkdir()
    ordered = sorted(results, key=lambda r: r.key)
    tsv(
        root / "fits.tsv",
        "arm source seed rate steps failed value",
        ((*r.key, r.steps, r.failed, r.value) for r in ordered),
    )
    tsv(
        root / "loss.tsv",
        "arm source seed rate first1 first2 first3 last1 last2 last3 mean1 mean2 mean3 const1 const2",
        ((*r.key, *r.losses, *r.constants) for r in ordered),
    )
    tsv(
        root / "timing.tsv",
        "arm source seed rate target setup graph updates finish tune standalone",
        (
            (
                *r.key,
                r.target,
                r.setup,
                r.capture,
                r.elapsed,
                r.finish,
                r.tune,
                bill(r, results, cost) + r.elapsed,
            )
            for r in ordered
        ),
    )
    tsv(
        root / "match.tsv",
        "arm source steps overrun",
        ((b.arm, b.source, b.steps, b.overrun) for b in budgets),
    )
    tsv(
        root / "budget.tsv",
        "arm source target overhead step achieved",
        (
            (
                b.arm,
                b.source,
                b.goal,
                b.overhead,
                b.unit,
                median(
                    bill(r, results, cost) + r.elapsed
                    for r in ordered
                    if r.arm == b.arm and r.rate == chosen[b.arm]
                ),
            )
            for b in budgets
        ),
    )
    for r in ordered:
        if not r.arm or r.rate != chosen[r.arm]:
            continue
        selected.append((*r.key, r.steps, r.failed, fallback))
        if not r.failed:
            source = _path(root, r.arm, r.seed, r.rate)
            shutil.copyfile(source, output / _file(r.arm, r.seed))
    tsv(output / "models.tsv", "arm source seed rate steps failed fallback", selected)
    deployments(output, [r.seed for r in ordered if r.arm == 0])


def train(
    fit,
    tune,
    marks,
    cost,
    root,
    *,
    device,
    graph,
    workers,
    override=None,
    expected=None,
    steps=SEQUENCE,
    seeds=SEEDS,
    rates=RATES,
):
    import torch

    from . import neural as net

    require(
        torch.get_num_threads() == 1, "use OMP_NUM_THREADS=1 for repeatable scoring"
    )
    same(fit.bits, marks.bits, "unpaired training targets")
    root.mkdir(exist_ok=False, parents=True)
    choice = fixed(fit)
    results = []
    # One discarded synthetic update initializes the device and Adam.
    # All actual graph captures and target calculations are still charged.
    warm = perf_counter()
    net.fit_direct(
        1,
        np.zeros((1, 254), np.float32),
        np.zeros((1, 21), np.float32),
        np.ones(1, int),
        0,
        0.001,
        device,
        1,
        graph=graph,
    )
    warm = perf_counter() - warm
    print(
        "backend",
        device,
        torch.__version__,
        torch.version.cuda,
        "graph",
        graph,
        "warmup",
        warm,
        flush=True,
    )
    if device.startswith("cuda"):
        print(
            "GPU",
            torch.cuda.get_device_name(device),
            torch.cuda.get_device_capability(device),
            torch.cuda.get_arch_list(),
            flush=True,
        )
    start = perf_counter()
    for seed in seeds:
        enc, row = _run(
            fit,
            tune,
            marks,
            None,
            root,
            workers,
            device,
            graph,
            choice,
            (0, 0, seed, 0, steps[0]),
        )
        results.append(row)
        for rate in rates:
            for arm in BASE:
                n = steps[1 if arm < 5 else 2]
                _, row = _run(
                    fit,
                    tune,
                    marks,
                    enc,
                    root,
                    workers,
                    device,
                    graph,
                    choice,
                    (arm, arm, seed, rate, n),
                )
                results.append(row)
    chosen = pick(results, BASE, seeds, rates)
    matched = lengths(results, chosen, cost, override, seeds, expected)
    print("selected", chosen, "budgets", matched, flush=True)
    for seed in seeds:
        enc = (
            net.load(_path(root, 0, seed, 0))
            if not any(r.seed == seed and r.arm == 0 and r.failed for r in results)
            else None
        )
        for rate in rates:
            for b in matched:
                _, row = _run(
                    fit,
                    tune,
                    marks,
                    enc,
                    root,
                    workers,
                    device,
                    graph,
                    choice,
                    (b.arm, b.source, seed, rate, b.steps),
                )
                results.append(row)
    chosen.update(pick(results, TIMED, seeds, rates))
    report(root, results, chosen, matched, cost, choice)
    print("all selections", chosen, "wall seconds", perf_counter() - start, flush=True)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("material", type=Path)
    parser.add_argument("output", type=Path)
    parser.add_argument("--device", default="cpu")
    parser.add_argument("--graph", action="store_true")
    parser.add_argument("--workers", type=int, default=1)
    parser.add_argument(
        "--lengths",
        type=Path,
        help="published match.tsv to reuse the three update counts",
    )
    args = parser.parse_args()
    require(1 <= args.workers <= 256, "workers")
    os.environ["CUBLAS_WORKSPACE_CONFIG"] = ":4096:8"
    import torch

    torch.set_num_threads(1)
    override = None
    expected = None
    if args.lengths:
        row = table(args.lengths, 4)
        same(row[:, 0], np.arange(11, 14), "control IDs")
        override = row[:, 2].tolist()
        expected = row[:, 1]
    train(
        *prepared(args.material),
        args.output,
        device=args.device,
        graph=args.graph,
        workers=args.workers,
        override=override,
        expected=expected,
    )


if __name__ == "__main__":
    main()
