"""Recount all tuning messages and compare the matched starts at each common rate."""

import argparse
from pathlib import Path

import numpy as np

from scripts.advance.data import locate, require, same, table

from . import grids, train, value
from .material import tsv
from .train import RATES, SEEDS

_ARMS = (*train.BASE, *train.TIMED)


def selection(fits, models, budget):
    """Use the numerical rows alone, without the trainer's selection code."""
    require(fits.shape == (200, 7) and models.shape == (65, 7), "incomplete schedules")
    require(budget.shape == (3, 4) and (budget[:, 2] >= 1).all(), "control lengths")
    same(budget[:, 0], [11, 12, 13], "control order")
    require(
        np.isin(budget[:, 3], [0, 1]).all() and np.isin(fits[:, 5], [0, 1]).all(),
        "failure status",
    )
    same(models[:, 6], np.full(65, models[0, 6]), "mixed fallback prices")
    require(models[0, 6] in value.ACTIVE, "inactive fallback")
    order = np.lexsort((fits[:, 2], fits[:, 3], fits[:, 0]))
    data = fits[order]
    same(data[:5, :5], [[0, 0, i, 0, 4900] for i in SEEDS], "encoder schedules")
    same(data[:5, 6], np.zeros(5), "encoder objective")
    f = data[5:].reshape(13, 3, 5, 7)
    score = f[:, :, :, 6].sum(axis=2)
    chosen = score.argmax(axis=1)
    direct = 5 + int(score[4:10].max(axis=1).argmax())
    same(budget[:, 1], [2, 4, direct], "timed Direct source")
    failed_encoder = data[:5, 5] != 0
    require(
        np.all(f[[0, 1, 2, 10], :, :, 5] >= failed_encoder),
        "success without an encoder",
    )
    failed = f[np.arange(13), chosen, :, 5].any(axis=1)
    for _, source, n, over in budget:
        if failed[source - 1] or failed[0]:
            require(n == over == 1, "failed timing source")
    for a in _ARMS:
        source, steps = (
            (a, 9800 if a <= 4 else 4900) if a <= 10 else budget[a - 11, 1:3]
        )
        same(
            f[a - 1, :, :, :5].reshape(-1, 5),
            [[a, source, k, r, steps] for r in RATES for k in SEEDS],
            "fit roster",
        )
    scheduled = models[np.lexsort((models[:, 2], models[:, 0]))]
    same(
        scheduled[:, :6],
        f[np.arange(13), chosen, :, :6].reshape(-1, 6),
        "incorrect deployed rate or failure",
    )
    summary = [
        (
            a,
            *f[a - 1, r - 1, 0, [1, 3, 4]],
            len(SEEDS),
            f[a - 1, r - 1, :, 5].sum(),
            score[a - 1, r - 1],
            chosen[a - 1] == r - 1,
        )
        for a in _ARMS
        for r in RATES
    ]
    paired = []
    for r in RATES:
        gap = f[0, r - 1, :, 6] - f[1, r - 1, :, 6]
        paired.append(
            (r, gap.sum(), (gap > 0).sum(), (gap == 0).sum(), (gap < 0).sum())
        )
    return summary, paired


def check(path, scores, w, payment):
    sent = np.frombuffer(path.read_bytes(), np.uint8)
    require(len(sent) == len(w), "message length")
    # Price the submitted messages on full-calibration targets, also on failed fits.
    chosen = locate(value.ACTIVE, sent)
    require(
        sum(
            int(x) * int(y)
            for x, y in zip(w, scores[np.arange(len(w)), chosen], strict=True)
        )
        == payment,
        "different tuning payment",
    )
    return sent


def publish(study, material, out):
    fits = table(study / "fits.tsv", 7)
    models = table(study / "deploy/models.tsv", 7)
    budget = table(study / "match.tsv", 4)
    summary, paired = selection(fits, models, budget)
    fit, tune, _, _ = train.prepared(material)
    require(models[0, 6] == train.fixed(fit), "different fallback")
    truth = value.matrix_scores(tune.full)
    catalogue = grids.make()
    batch = catalogue.take(catalogue.fold == 2)
    same(tune.x, value.inputs(grids.compile_grid(batch.grid)), "tuning order")
    same(tune.weights, value.weights(batch), "tuning weights")
    messages = []
    labels = []
    for a, _, k, r, _, failed, payment in sorted(map(tuple, fits)):
        if not a:
            continue
        label = int(100 * a + k)
        path = study / "fits" / str(a) / str(r) / f"{label}.u8"
        sent = check(path, truth, tune.weights, payment)
        if failed:
            require((sent == models[0, 6]).all(), "incorrect failure fallback")
        messages.append(sent)
        labels.append(str(10 * label + r))
    out.mkdir(exist_ok=False, parents=True)
    tsv(
        out / "selection.tsv",
        "arm source rate steps starts failures weighted selected",
        summary,
    )
    tsv(out / "shared.tsv", "rate JEPA_minus_Depth wins ties losses", paired)
    tsv(
        out / "tuning.tsv",
        "id mass " + " ".join(labels),
        np.column_stack([batch.ids, tune.weights, *messages]),
    )
    for name in ("fits", "budget", "loss", "timing", "match"):
        (out / f"{name}.tsv").write_bytes((study / f"{name}.tsv").read_bytes())


if __name__ == "__main__":
    cli = argparse.ArgumentParser(description=__doc__)
    cli.add_argument("study", type=Path)
    cli.add_argument("material", type=Path)
    cli.add_argument("output", type=Path)
    args = cli.parse_args()
    publish(args.study, args.material, args.output)
