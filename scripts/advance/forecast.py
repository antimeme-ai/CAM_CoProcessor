"""Forecast from input bands and fitting material, with no B execution tables."""

from dataclasses import dataclass
from hashlib import sha256
from pathlib import Path

import numpy as np

from .data import MAX_COST, Fold, Goals, prices, require, same, table
from .experiment import Timings
from .fit import SEEDS, Bundle, arrays, write
from .footprints import components, disconnected, features, rule
from .network import Arm, predict, select
from .prices import Rows, neighbors, rounded

PUBLISHED_RULE = 9
BANDS = 11
GEOMETRY = 12
HYBRID = 13
MODELS = tuple(100 * int(arm) + seed for arm in Arm for seed in SEEDS)
ORDINARY = (PUBLISHED_RULE, BANDS, GEOMETRY, *MODELS)
WIDER = (BANDS, GEOMETRY, *(100 * int(Arm.PRICE) + seed for seed in SEEDS))
_PRICE_HEADER = "n joint L12 L17 L34 L68 L102 L136 L192 L196 L204 L238 L255"


_SELECTION = "model arm seed run ranking rate aux steps failed"
_SUPPORT = (
    "goal "
    + " ".join(f"d{j}" for j in range(21))
    + " first legal second distinct allowed partial"
)


def signature(path, second):
    names = ("hybrid.tsv", "support.tsv") if second else ("normal.tsv", "wide.tsv")
    return "".join(
        sha256((path / file).read_bytes()).hexdigest() + "  " + file + "\n"
        for file in names
    )


def sealed(path, second, save=False):
    digest = signature(path, second)
    if save:
        with (path / "sha256.txt").open("x") as f:
            f.write(digest)
    else:
        require((path / "sha256.txt").read_text() == digest, "forecast files changed")


def deployment_signature(deployment):
    base = Path(deployment)
    files = [
        "selected.tsv",
        "prices.npz",
        *(f"{r[0]}.npz" for r in schedule(base) if not r[8]),
    ]
    return "".join(
        sha256((base / file).read_bytes()).hexdigest() + "  " + file + "\n"
        for file in files
    )


def _read(path, names):
    with path.open() as f:
        require(f.readline().split() == names.split(), "unexpected table header")
    return table(path, len(names.split()))


def _student(path, arm):
    params = arrays(path)
    out = 12 if arm == Arm.PRICE else 8
    require(
        [v.shape for v in params] == [(900, 32), (32,), (32, out), (out,)],
        "wrong student",
    )
    require(
        all(v.dtype == np.float64 and np.isfinite(v).all() for v in params),
        "invalid student weights",
    )
    return params


def schedule(deployment):
    data = _read(deployment / "selected.tsv", _SELECTION)
    same(data[:, 0], MODELS, "missing or duplicate selected model")
    same(data[:, 0], 100 * data[:, 1] + data[:, 2], "model identity")
    same(data[:, 1], data[:, 0] // 100, "arm identity")
    same(
        data[:, 3],
        data[:, 1] * 100000
        + data[:, 4] * 10000
        + data[:, 5] * 1000
        + data[:, 6] * 100
        + data[:, 2],
        "run identity",
    )
    require(
        np.all(
            (data[:, 4] <= 1)
            & (data[:, 5] <= 2)
            & (data[:, 6] <= 3)
            & (data[:, 7] >= 2400)
            & (data[:, 8] <= 1)
        ),
        "invalid selection fields",
    )
    for a in Arm:
        group = data[data[:, 1] == a]
        require(np.all(group[:, 4:8] == group[0, 4:8]), "seed-dependent setting")
        rank, rate, aux, steps = group[0, 4:8]
        require((aux > 0) == a.auxiliary, "auxiliary setting")
        require(steps == 2400 or a == Arm.EXTENDED, "step count")
        if a == Arm.PRICE:
            require(rank == 0, "price regression")
        else:
            same([rank, rate], data[0, 4:6], "unpaired objective")
        if Arm.BLANK <= a <= Arm.BLIND:
            require(aux == data[data[:, 1] == Arm.JOINT, 6][0], "unpaired auxiliary")
    return data


@dataclass
class Forecast:
    codes: dict[int, np.ndarray]
    wide: dict[int, Rows]

    def code(self, number):
        return self.codes[number]


def evaluate(bands, deployment):
    """No identities or schedule of queried jobs enter any prediction."""
    book = Bundle.load(deployment / "prices.npz")
    models = schedule(deployment)
    timing = Timings()
    codes = {PUBLISHED_RULE: rule(bands)}
    timing.end(PUBLISHED_RULE, len(bands))
    wide = {BANDS: neighbors(book.bands, book.loss, bands)}
    codes[BANDS] = book.project(wide[BANDS])
    timing.end(BANDS, len(bands))
    wide[GEOMETRY] = neighbors(book.features, book.loss, features(bands))
    codes[GEOMETRY] = book.project(wide[GEOMETRY])
    timing.end(GEOMETRY, len(bands))
    for model, arm, *_, failed in models:
        key = int(model)
        a = Arm(arm)
        student = None if failed else _student(deployment / f"{key}.npz", a)
        timing.reset()
        if student is None:
            code = np.full(len(bands), book.fallback, int)
            if a == Arm.PRICE:
                n, h = book.rows.n[book.fallback], book.rows.h[book.fallback]
                wide[key] = Rows(np.full(len(bands), n), np.tile(h, (len(bands), 1)))
        else:
            output = predict(bands, student, book.keep(a))
            if a == Arm.PRICE:
                wide[key] = rounded(output)
                code = book.project(wide[key])
            else:
                code = select(output, book.rows.active)
        timing.end(key, len(bands))
        require(np.all(book.rows.active[code]), "inactive forecast")
        codes[key] = code
    return Forecast(codes, wide), timing


def batch_ids(g, development):
    if development:
        return g.jobs(Fold.DEVELOPMENT)[1]
    return np.concatenate([g.jobs(fold)[1] for fold in (Fold.COMPARE, Fold.UNIFORM)])


def ordinary(base, deployment, output, development=False):
    """Only the fixed geometry files and the deployment directory are read."""
    output = Path(output)
    output.mkdir()
    g = Goals(base)
    ids = batch_ids(g, development)
    result, timing = evaluate(g.bands(ids), Path(deployment))
    write(
        output / "normal.tsv",
        "goal " + " ".join(map(str, ORDINARY)),
        np.column_stack([ids, *[result.codes[k] for k in ORDINARY]]),
    )
    write(
        output / "wide.tsv",
        "goal method " + _PRICE_HEADER,
        (
            (m, k, result.wide[k].n[i], *result.wide[k].h[i])
            for k in WIDER
            for i, m in enumerate(ids)
        ),
    )
    timing.save(output / "seconds.tsv")
    sealed(output, False, True)
    (output / "deployment.txt").write_text(deployment_signature(deployment))
    checked = read(output, ids, deployment)
    for k in ORDINARY:
        same(result.code(k), checked.code(k), "changed message")
    for k in WIDER:
        same(result.wide[k].n, checked.wide[k].n, "changed denominator")
        same(result.wide[k].h, checked.wide[k].h, "changed price")


def read(path, ids, deployment=None):
    sealed(path, False)
    c = _read(path / "normal.tsv", "goal " + " ".join(map(str, ORDINARY)))
    same(c[:, 0], ids, "forecast goals")
    require(np.all(c[:, 1:] < 8) and np.all(c[:, 1] < 7), "message out of range")
    p = _read(path / "wide.tsv", "goal method " + _PRICE_HEADER)
    same(p[:, 0], np.tile(ids, len(WIDER)), "price goals")
    same(p[:, 1], np.repeat(WIDER, len(ids)), "price methods")
    require(np.all(p[:, 2] > 0), "zero denominator")
    offers = {
        k: Rows(x[:, 2], x[:, 3:])
        for k, x in zip(WIDER, np.split(p, len(WIDER)), strict=True)
    }
    result = Forecast(dict(zip(ORDINARY, c[:, 1:].T, strict=True)), offers)
    if deployment is not None:
        deployment = Path(deployment)
        require(
            (path / "deployment.txt").read_text() == deployment_signature(deployment),
            "deployment changed after forecasting",
        )
        book = Bundle.load(deployment / "prices.npz")
        failed = {int(row[0]) for row in schedule(deployment) if row[-1]}
        require(book.rows.active[c[:, 2:]].all(), "inactive saved code")
        for model in failed:
            require(np.all(result.code(model) == book.fallback), "failed fallback")
        for key, r in offers.items():
            if key in failed:
                require(
                    np.all(r.n == book.rows.n[book.fallback])
                    and np.all(r.h == book.rows.h[book.fallback]),
                    "failed price forecast",
                )
            else:
                same(book.project(r), result.code(key), "saved projection")
                if key >= 100:
                    require(np.all(r.n == 1024), "price resolution")
                else:
                    require(np.all(r.n <= len(book.bands)), "neighbor count")
    return result


@dataclass
class Hybrid:
    codes: np.ndarray
    wide: Rows
    d: np.ndarray
    work: np.ndarray


def evaluate_hybrid(bands, deployment):
    """Fresh responses on disconnected jobs. Use geometry neighbors elsewhere."""
    book = Bundle.load(deployment / "prices.npz")
    timing = Timings()
    two = np.array([len(components(g)) == 2 for g in bands])
    timing.end(1, len(bands))
    n = np.ones(len(bands), np.int64)
    h = np.zeros((len(bands), 12), np.int64)
    d = np.zeros((len(bands), 21), np.int64)
    work = np.zeros((len(bands), 6), np.int64)
    if not two.all():
        near = neighbors(book.features, book.loss, features(bands[~two]))
        n[~two], h[~two] = near.n, near.h
    timing.end(2, int((~two).sum()))
    for i in np.flatnonzero(two):
        d[i], work[i] = disconnected(bands[i])
    h[two] = prices(d[two])[1]
    timing.end(3, int(two.sum()))
    rows = Rows(n, h)
    codes = book.project(rows)
    timing.end(4, len(bands))
    return Hybrid(codes, rows, d, work), timing


def hybrid(base, deployment, ordinary_path, output, development=False):
    output = Path(output)
    g = Goals(base)
    ids = batch_ids(g, development)
    first = read(Path(ordinary_path), ids, deployment)
    output.mkdir()
    answer, timing = evaluate_hybrid(g.bands(ids), Path(deployment))
    write(
        output / "hybrid.tsv",
        "goal code " + _PRICE_HEADER,
        np.column_stack((ids, answer.codes, answer.wide.n, answer.wide.h)),
    )
    write(
        output / "support.tsv",
        _SUPPORT,
        np.column_stack((ids, answer.d, answer.work)),
    )
    timing.save(output / "seconds.tsv")
    sealed(output, True, True)
    saved = read_hybrid(output, ids, Path(deployment), g.bands(ids), first)
    same(answer.d, saved.d, "hybrid support")
    same(answer.codes, saved.codes, "hybrid code")


def read_hybrid(path, ids, deployment=None, bands=None, first=None):
    sealed(path, True)
    a = _read(path / "hybrid.tsv", "goal code " + _PRICE_HEADER)
    b = _read(path / "support.tsv", _SUPPORT)
    same(a[:, 0], ids, "hybrid forecast order")
    same(b[:, 0], ids, "hybrid response order")
    require(np.all((a[:, 1] < 8) & (a[:, 2] > 0)), "hybrid forecast")
    result = Hybrid(a[:, 1], Rows(a[:, 2], a[:, 3:]), b[:, 1:22], b[:, 22:])
    h = prices(result.d)[1]
    require(
        np.all(
            (result.work[:, 1] <= result.work[:, 0])
            & (result.work[:, 3] <= result.work[:, 2])
            & (result.work[:, 4] <= result.work[:, 3])
            & (result.work[:, 5] <= result.work[:, 2] // 16)
        ),
        "work counters",
    )
    if deployment is not None:
        book = Bundle.load(Path(deployment) / "prices.npz")
        same(result.codes, book.project(result.wide), "hybrid projection")
        require(
            bands is not None and first is not None and len(bands) == len(ids),
            "missing geometry or baseline",
        )
        one = np.array([len(components(g)) == 1 for g in bands])
        require(
            not result.d[one].any() and not result.work[one].any(),
            "spurious disconnected solver",
        )
        same(first.code(GEOMETRY)[one], result.codes[one], "changed fallback")
        same(first.wide[GEOMETRY].n[one], result.wide.n[one], "fallback denominator")
        same(first.wide[GEOMETRY].h[one], result.wide.h[one], "fallback sums")
        require(np.all(result.wide.n[~one] == 1), "disconnected denominator")
        same(result.wide.h[~one], h[~one], "disconnected support totals")
    return result


def export(deployment, path):
    """Little endian dimensions, eight exact rows and the seed-11 Joint student."""
    book = Bundle.load(deployment / "prices.npz")
    records = schedule(deployment)
    failed = int(records[records[:, 0] == 311, 8].item())
    header = [25, 9, 16, 900, 32, 8, 12, failed, book.fallback]
    entries = np.column_stack((book.rows.n, book.rows.h))
    require(np.all(entries[:, 1:] <= entries[:, :1] * MAX_COST), "invalid table")
    params = np.empty(0, dtype="<f8")
    if not failed:
        student = _student(deployment / "311.npz", Arm.JOINT)
        params = np.concatenate([m.ravel() for m in student]).astype("<f8")
        require(np.all(np.isfinite(params)), "nonfinite parameters")
    with path.open("xb") as f:
        f.write(b"CAMADV01")
        f.write(np.array(header, dtype="<u4").tobytes())
        f.write(entries.astype("<u4").tobytes())
        f.write(params.tobytes())
