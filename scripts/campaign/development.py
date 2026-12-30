"""Choose on paid development logs. A whole task is a paired comparison unit."""

import argparse
from pathlib import Path

import numpy as np

from . import banks, bridge, logs, plans, population
from .layout import validate_policy

STRENGTHS = (2, 16, 128)


def training(full):
    if full.shape != (2, 12, 3, 4096, 4, 2):
        raise ValueError("use only the development split to select settings")
    return full[:, :, :, :512].reshape(72, 512, 4, 2)


def evaluate(laws, policies):
    """Price complete decisions at 6.5. Recover every repeated fit's value."""
    validate_policy(policies)
    if (
        policies.ndim < 4
        or policies.shape[:2] != laws.shape[:2]
        or laws.shape[2:] != (8, 2, 3)
    ):
        raise ValueError("expected matched task and policy batches")
    net = np.empty(policies.shape[:-1])
    for f, i in np.ndindex(laws.shape[:2]):
        unique, reverse = np.unique(
            policies[f, i].reshape(-1, 285), axis=0, return_inverse=True
        )
        actions = bridge.audit(unique, 13)
        result = bridge.score(actions, population.weights(laws[f, i]), 13, unique)
        net[f, i] = result.net[reverse].reshape(net[f, i].shape)
    return net


def select(y):
    """Final index is the alternative. Ties follow the published order."""
    if y.shape[:3] != (2, 12, 3) or y.ndim < 4 or not np.isfinite(y).all():
        raise ValueError("incomplete or nonfinite development panel")
    score = y.reshape(-1, y.shape[-1]).mean(0)
    return int(np.flatnonzero(score.max() - score <= 1.0e-11)[0])


def strength(root, destination):
    data = training(logs.read(root / "paid", logs.Rule.FULL, split=0))
    raw = banks.full(data)
    code = np.stack(
        [
            plans.solve(banks.single(banks.smooth(raw, k).one), 13).code
            for k in STRENGTHS
        ],
        axis=1,
    )
    laws = np.load(root / "private/laws.npy", allow_pickle=False)
    y = evaluate(laws, code.reshape(2, 12, 3, len(STRENGTHS), 285))
    winner = select(y)
    destination.parent.mkdir(exist_ok=True, parents=True)
    with destination.open("w", encoding="utf-8") as out:
        print(
            "family",
            "task",
            "repeat",
            *(f"net_{k}" for k in STRENGTHS),
            sep="\t",
            file=out,
        )
        for key in np.ndindex(2, 12, 3):
            print(*key, *(f"{v:.12f}" for v in y[key]), sep="\t", file=out)
    print("development · net per four starts")
    for k, line in zip(STRENGTHS, y.mean((1, 2)).T, strict=True):
        print(k, *[f"{v:.9f}" for v in [*line, line.mean()]])
    print("chosen strength", STRENGTHS[winner])
    return STRENGTHS[winner]


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("root", type=Path)
    parser.add_argument("destination", type=Path)
    args = parser.parse_args()
    strength(args.root, args.destination)


if __name__ == "__main__":
    main()
