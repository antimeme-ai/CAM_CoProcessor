"""Select eight training budgets on the development split alone."""

import argparse
from pathlib import Path

import numpy as np

from . import banks, development, issue, logs, spectrum, training
from .nets import Arch

RATES = (0.003, 0.01, 0.03)
LENGTHS = (96, 384)
OPTIONS = tuple((n, r) for n in LENGTHS for r in RATES)


def choose(scores):
    """Keep family, task, repeat, start, architecture and candidate distinct."""
    if scores.shape != (2, 12, 3, 3, len(Arch), len(OPTIONS)):
        raise ValueError("the development panel is incomplete")
    return np.array([development.select(scores[..., a, :]) for a in Arch])


def development_data(root):
    data = development.training(logs.read(root / "paid", logs.Rule.FULL, split=0))
    bank = banks.smooth(banks.full(data), 128)
    ids = np.array([[0, *v] for v in np.ndindex(2, 12, 3)])
    return training.starts(bank, ids)


def smoke(root, device):
    """Two paid logs, three starts each. No logs from the private directory."""
    data = logs.read(root / "paid", logs.Rule.FULL, example=True)
    from . import learn

    learn.setup(device)
    bank = banks.smooth(banks.full(data[:, 0, 0]), 128)
    run = training.starts(bank, np.array([[0, f, 0, 0] for f in (0, 1)]))
    for arch in Arch:
        info, w, _ = run.prepare(arch)
        fit = learn.train(info, arch, w, device, 0.01, (16,))[0]
        check = training.replay(info, arch, fit.theta, fit.pred)
        result = check.plan(run.common, (13, 14), (issue.primary(arch),))
        if not check.valid.all():
            raise ArithmeticError("failure during smoke run")
        print(
            arch.name,
            "loss",
            f"{check.cpu.loss.mean():.9f}",
            "changed bytes",
            result.changed.sum(),
            flush=True,
        )


def _mean(values, ok):
    return float(np.mean(values[ok])) if ok.any() else np.nan


def _max(values, ok):
    return float(np.max(values[ok])) if ok.any() else np.nan


def sweep(root, destination, device):
    from . import learn

    data = development_data(root)
    destination.mkdir(parents=True, exist_ok=False)
    learn.setup(device)
    info, w, _ = data.prepare(Arch.JEPA7)
    learn.train(info, Arch.JEPA7, w, device, 0.01, (3,))
    reference = spectrum.fit(data.bank.pair)
    n = len(data.ids)
    code = np.empty((n, len(Arch), 6, 285), np.uint8)
    failed = np.empty(code.shape[:-1], bool)
    stats = []
    for arch in Arch:
        info, w, start = data.prepare(arch)
        for rate in RATES:
            for fit in learn.train(info, arch, w, device, rate, LENGTHS):
                j = OPTIONS.index((fit.steps, rate))
                check = training.replay(info, arch, fit.theta, fit.pred)
                result = check.plan(data.common, (13,), (issue.primary(arch),))
                code[:, arch, j] = result.actions[:, 0, 0]
                ok = check.valid
                failed[:, arch, j] = ~ok
                loss = check.cpu.loss
                gap = np.nan
                if arch.aligned:
                    delta = loss - reference.optimum(arch.width)
                    if np.any(delta[ok] < -1.0e-10):
                        raise ArithmeticError(
                            "reported loss below the attainable minimum"
                        )
                    gap = _mean(delta, ok)
                stats.append(
                    (
                        int(arch),
                        j,
                        fit.steps,
                        rate,
                        n,
                        arch.trainable,
                        start,
                        fit.seconds,
                        check.reload_seconds,
                        result.seconds,
                        int((~ok).sum()),
                        result.changed.sum(),
                        result.active.sum(),
                        _max(check.error, ok),
                        _mean(loss, ok),
                        gap,
                        _max(check.cpu.center, ok),
                        _max(check.cpu.white, ok),
                    )
                )
                print(
                    arch.name,
                    rate,
                    fit.steps,
                    "failures",
                    (~ok).sum(),
                    "bytes changed",
                    result.changed.sum(),
                    "fit s",
                    f"{fit.seconds:.3f}",
                    flush=True,
                )
    # From this line onward the evaluator can access the generating laws.
    policies = code.reshape(2, 12, 3, 3, len(Arch), 6, 285)
    np.save(destination / "choices.npy", policies, allow_pickle=False)
    laws = np.load(root / "private/laws.npy", allow_pickle=False)
    y = development.evaluate(laws, policies)
    selected = choose(y)
    with (destination / "development.tsv").open("w", encoding="utf-8") as file:
        print(
            "family",
            "task",
            "repeat",
            "start",
            "arch",
            "setting",
            "failure",
            "net",
            sep="\t",
            file=file,
        )
        failure = failed.reshape(y.shape)
        for key in np.ndindex(y.shape):
            print(*key, int(failure[key]), f"{y[key]:.12f}", sep="\t", file=file)
    with (destination / "tuning.tsv").open("w", encoding="utf-8") as file:
        header = "arch setting steps rate fits trainable setup_s training_s reload_s planning_s failed bytes active max_error loss gap center white balanced independent mean chosen"
        print(*header.split(), sep="\t", file=file)
        for row in sorted(stats):
            a, j = row[:2]
            values = y[..., a, j].mean((1, 2, 3))
            report = (*row, *values, values.mean(), int(selected[a] == j))
            print(
                *(
                    f"{v:.12g}" if isinstance(v, (float, np.floating)) else v
                    for v in report
                ),
                sep="\t",
                file=file,
            )
    for a, j in enumerate(selected):
        print(Arch(a).name, int(j), *OPTIONS[j], f"{y[..., a, j].mean():.12f}")
    return selected


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("root", type=Path)
    parser.add_argument("destination", type=Path, nargs="?")
    parser.add_argument("--device", default="cpu")
    parser.add_argument("--smoke", action="store_true")
    args = parser.parse_args()
    if args.smoke and args.destination is None:
        smoke(args.root, args.device)
    elif not args.smoke and args.destination is not None:
        sweep(args.root, args.destination, args.device)
    else:
        parser.error("provide a new directory for the sweep, or --smoke alone")


if __name__ == "__main__":
    main()
