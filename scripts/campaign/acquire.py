"""Create independent physical training logs. Fitters need only the paid directory."""

import argparse
from pathlib import Path
from time import perf_counter

import numpy as np

from . import bridge, population
from .logs import Rule
from .streams import Purpose, stream


def laws(split, count):
    return np.stack(
        [[population.task(split, f, i) for i in range(count)] for f in range(2)]
    )


def generate(root, split, example=False):
    if split not in (0, 1) or (example and split):
        raise ValueError("use the development split for a small example")
    root.mkdir(exist_ok=False, parents=True)
    paid = root / "paid"
    private = root / "private"
    private.mkdir()
    task_count = 1 if example else (12, 96)[split]
    repeats = 1 if example else 3
    n = 512 if example else 4096
    tasks = laws(split, task_count)
    reference = [population.study(f) for f in range(2)]
    if split:
        reference.extend(laws(0, 12))
    population.distinct(*reference, *tasks)
    np.save(private / "laws.npy", tasks, allow_pickle=False)
    profiles = np.empty((2, task_count, repeats, n, 4), np.uint8)
    for f, i, r in np.ndindex(*profiles.shape[:3]):
        rng = stream(Purpose.PIECES, split, f, i, r)
        # Even the small example uses the exact prefix of the longer run.
        profiles[f, i, r] = population.sample(tasks[f, i], 4096, rng)[:n]
    np.save(private / "profiles.npy", profiles, allow_pickle=False)
    stage = root / "incomplete"
    stage.mkdir()
    for rule in Rule:
        start = perf_counter()
        data = np.empty((*profiles.shape, 2), np.uint8)
        surveys = np.empty((*profiles.shape[:-1], 6), np.uint8)
        for f in range(2):
            for i in range(0, task_count, 8):
                idx = (f, slice(i, i + 8))
                log, audit = bridge.collect(profiles[idx].reshape(-1, 4), rule)
                data[idx] = log.reshape(data[idx].shape)
                surveys[idx] = audit.reshape(surveys[idx].shape)
        np.save(private / f"{int(rule)}.npy", surveys, allow_pickle=False)
        np.save(stage / f"{int(rule)}.npy", data, allow_pickle=False)
        print(
            f"rule {int(rule)} · {data.size // 8} campaigns · {perf_counter() - start:.3f} s",
            flush=True,
        )
    stage.rename(paid)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("root", type=Path)
    parser.add_argument("--split", type=int, choices=(0, 1), default=0)
    parser.add_argument("--example", action="store_true")
    args = parser.parse_args()
    generate(args.root, args.split, args.example)


if __name__ == "__main__":
    main()
