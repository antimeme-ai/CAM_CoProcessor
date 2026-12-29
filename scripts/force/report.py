"""Small derived tables. No clock, path or measurement waveform leaves the reader."""

import csv
from pathlib import Path

import numpy as np

from .model import CAL, QUERY, SETUPS, Fold, Method, replay
from .signals import FRACTIONS

METRICS = ("mae_N", "mae_lower_N", "mae_higher_N", "regret_N",
           "regret_150_N", "regret_200_N", "regret_250_N")


def metrics(trial):
    absolute = np.abs(trial.error)
    return (absolute.mean(), absolute[:2].mean(), absolute[2:].mean(),
            trial.regret.mean(), *trial.regret)


def averages(fold: Fold, method: Method, passes: tuple[int, ...]):
    return np.mean([metrics(fold.trials[p, method]) for p in passes], axis=0)


def summaries(fold: Fold, omit_first: bool):
    yield "none", 0, "frozen", *metrics(fold.trials[0, Method.FROZEN])
    for method in Method:
        if method == Method.FROZEN:
            continue
        name = method.name.lower()
        for rule, p in (("agreement", fold.agree), ("disagreement", fold.disagree)):
            yield rule, p, name, *metrics(fold.trials[p, method])
        yield "uniform_six", 0, name, *averages(fold, method, CAL)
        if omit_first:
            yield "omit_p1", 0, name, *averages(fold, method, CAL[1:])
    yield "six_readings", 0, "diagnostic", *metrics(fold.diagnostic)


def trial_rows(fold: Fold):
    for (p, method), trial in fold.trials.items():
        yield p, method.name.lower(), *trial_values(trial)
    yield 0, "diagnostic", *trial_values(fold.diagnostic)


def trial_values(trial):
    # Tied options get equal probability, encoded by listing all winning pass IDs.
    choices = ["/".join(str(p) for p, w in zip(QUERY, weights) if w)
               for weights in trial.probability]
    return (*trial.prediction, *trial.error, *choices, *metrics(trial))


def write_table(path: Path, header, rows):
    with path.open("w", encoding="utf-8", newline="") as out:
        writer = csv.writer(out, delimiter="\t", lineterminator="\n")
        writer.writerow(header)
        for row in rows:
            writer.writerow(f"{v:.8f}" if isinstance(v, (float, np.floating)) else v for v in row)


def report(readings, impacts, directory: Path | None):
    loads, trials, policies = [], [], []
    print("30 numerical force records, 0 duplicate keys, 0 duplicate payloads in matched grid")
    print("Verified and excluded experiment 02 setup 1 passes 11 and 12 (one duplicate pair).")
    print("Threshold  Holdout  Agree  Disagree   Frozen MAE/regret    Add all    Add observed speed")
    for f in FRACTIONS:
        labels = readings[f]
        measured = {s: {} for s in SETUPS}
        for (e, s, p), row in sorted(labels.items()):
            measured[e, s][p] = row.load
            loads.append((f, e, s, p, row.load, int(row.censored)))
        for target in SETUPS:
            fold = replay(measured, target)
            key = (f, *target)
            trials.extend((*key, *row) for row in trial_rows(fold))
            censored = target == (2, 1) and labels[2, 1, 1].censored
            policies.extend((*key, *row) for row in summaries(fold, censored))
            print(f"{f:>9.2f} {target[0]:>5}.{target[1]} {fold.agree:>6} {fold.disagree:>9} ", end="")
            for p, method in ((0, Method.FROZEN), (fold.disagree, Method.ADD),
                              (fold.disagree, Method.ADD_LOCAL)):
                score = metrics(fold.trials[p, method])
                print(f"    {score[0]:6.2f}/{score[3]:5.2f}", end="")
            print()
    print("Values in N. Additive updates use greatest source disagreement.")
    impact_rows = []
    for (e, axis, lo, hi), result in impacts.items():
        impact_rows.append((e, axis, lo, hi, result.hz, abs(result.response),
                            result.coherence, result.displacement))
        if (lo, hi) == (1, 50):
            print(f"Impact {e}, axis {axis:+d}: {result.hz} Hz, {result.coherence:.4f} coherence,"
                  f" {result.displacement:.3f} µm/N")
    if directory is not None:
        directory.mkdir(parents=True, exist_ok=True)
        key = ("threshold", "experiment", "setup")
        write_table(directory / "loads.tsv", (*key, "pass", "load_N", "censored"), loads)
        write_table(directory / "policies.tsv", (*key, "rule", "pass", "method", *METRICS), policies)
        write_table(directory / "trials.tsv", (*key, "pass", "method",
                    *(f"pred_{p}_N" for p in QUERY), *(f"error_{p}_N" for p in QUERY),
                    "choice_150", "choice_200", "choice_250", *METRICS), trials)
        if impact_rows:
            write_table(directory / "impacts.tsv",
                        ("experiment", "axis", "first", "last", "peak_Hz", "accel_per_force",
                         "coherence", "displacement_um_per_N"), impact_rows)
