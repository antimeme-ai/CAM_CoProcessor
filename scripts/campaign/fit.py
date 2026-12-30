"""Fit each registered campaign estimator from a directory of paid arrays."""

import argparse
import multiprocessing
from concurrent.futures import ProcessPoolExecutor
from itertools import repeat
from pathlib import Path
from time import perf_counter

import numpy as np

from . import fitting, logs, records, registry
from .records import Panel


def _timing(folder, index, common, components):
    # 0 is common preprocessing for this pass. Positive IDs are fitted models.
    with (folder / f"{index}.tsv").open("x", encoding="utf-8") as file:
        print("fit", "count", "prepare_s", "train_s", "reload_s", sep="\t", file=file)
        print(0, 0, common, 0, 0, sep="\t", file=file)
        for key, n, times in components:
            print(key, n, *times, sep="\t", file=file)


def classical(job, log, root):
    folder = job.folder(root)
    folder.mkdir(parents=True, exist_ok=False)
    t = perf_counter()
    paid = records.Paid.create(job, log)
    batch = fitting.Batch(paid)
    batch.prepare_classical()
    common = perf_counter() - t
    batch.save(folder)
    times = []
    for m in registry.fits(job.n):
        if m.arm >= 30:
            continue
        row, elapsed = fitting.nonneural(batch, m)
        row.save(folder / f"{m.key}.npz", paid, m)
        times.append((m.key, len(row.valid), elapsed))
    _timing(folder, 0, common, times)
    return len(times) * len(batch.ids)


def neural(job, root, device):
    from . import learn

    learn.setup(device)
    folder = job.folder(root)
    batch = fitting.Batch.open(folder, job)
    t = perf_counter()
    for source in batch.sources:
        batch.net_inputs(source)
    common = perf_counter() - t
    times = []
    count = failures = 0
    for m in registry.fits(job.n):
        if m.arm < 30:
            continue
        row, elapsed = batch.neural(m, device)
        row.save(folder / f"{m.key}.npz", batch.paid, m)
        count += len(row.valid)
        failures += int((~row.valid).sum())
        times.append((m.key, len(row.valid), elapsed))
    _timing(folder, 1, common, times)
    return count, failures


def run(paid, root, panel, device, workers):
    jobs = records.jobs(panel)
    if workers < 1:
        raise ValueError("use at least one worker")
    sources = [
        logs.read(
            paid,
            rule,
            split=panel if panel != Panel.SMALL else None,
            example=panel == Panel.SMALL,
        )
        for rule in range(1, 6)
    ]
    root.mkdir(exist_ok=False, parents=True)
    inputs = (np.stack([job.extract(a) for a in sources]) for job in jobs)
    if workers == 1:
        for j, data in zip(jobs, inputs, strict=True):
            print(j.n, j.index, "classical", classical(j, data, root), flush=True)
    else:
        with ProcessPoolExecutor(
            max_workers=workers, mp_context=multiprocessing.get_context("spawn")
        ) as pool:
            result = pool.map(classical, jobs, inputs, repeat(root))
            for j, count in zip(jobs, result, strict=True):
                print(j.n, j.index, "classical", count, flush=True)
    from . import learn
    from .nets import Arch

    learn.setup(device)
    warm = fitting.Batch.open(jobs[0].folder(root), jobs[0])
    info, initial, _ = warm.net_inputs(1).prepare(Arch.JEPA7)
    learn.train(info, Arch.JEPA7, initial, device, 0.01, (3,))
    for j in jobs:
        count, bad = neural(j, root, device)
        print(j.n, j.index, "network", count, "failed", bad, flush=True)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("paid", type=Path)
    parser.add_argument("root", type=Path)
    parser.add_argument("--panel", type=int, choices=(0, 1, 2), required=True)
    parser.add_argument("--device", default="cpu")
    parser.add_argument("--workers", type=int, default=1)
    args = parser.parse_args()
    run(args.paid, args.root, Panel(args.panel), args.device, args.workers)


if __name__ == "__main__":
    main()
