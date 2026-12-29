"""Fit one setting, or choose settings by completed five-seed rounds."""

import time
from dataclasses import dataclass
from math import ceil
from pathlib import Path
from statistics import median

import numpy as np

from .data import MAX_COST, require, same
from .network import (
    Adam,
    Arm,
    Streams,
    Training,
    batch,
    encode,
    initial,
    loss,
    predict,
    sample,
    scales,
    select,
)
from .prices import Rows, rounded
from .questions import Questions

SEEDS = (11, 23, 37, 53, 71)
RATES = (0.0003, 0.001, 0.003)
WEIGHTS = (0.0, 0.03, 0.1, 0.3)


def write(path, header, rows):
    with path.open("x") as f:
        print(*header.split(), sep="\t", file=f)
        for row in rows:
            print(
                *(
                    int(x) if isinstance(x, (int, np.integer, bool, np.bool_)) else x
                    for x in row
                ),
                sep="\t",
                file=f,
            )


def arrays(path):
    with np.load(path, allow_pickle=False) as data:
        return tuple(data[name] for name in data)


@dataclass
class Bundle:
    """Fitting material only. No metadata or outcomes for tuning or comparison."""

    rows: Rows
    seven: Rows
    refitted: Rows
    c: np.ndarray
    u: np.ndarray
    bands: np.ndarray
    loss: np.ndarray
    features: np.ndarray
    sites: np.ndarray
    fallback: int

    def save(self, path):
        np.savez(
            path,
            self.rows.n,
            self.rows.h,
            self.seven.n,
            self.seven.h,
            self.refitted.n,
            self.refitted.h,
            self.c,
            self.u,
            self.bands,
            self.loss,
            self.features,
            self.sites,
            self.fallback,
        )

    @classmethod
    def load(cls, path):
        a = arrays(path)
        v = cls(Rows(*a[:2]), Rows(*a[2:4]), Rows(*a[4:6]), *a[6:-1], int(a[-1]))
        require(
            len(v.rows.n) == 8 and 0 <= v.fallback < 8 and v.rows.active[v.fallback],
            "invalid deployment dictionary",
        )
        require(
            v.c.shape == (8,)
            and v.u.shape == (8, 12)
            and v.c.dtype == v.u.dtype == np.int64
            and 0 < len(v.loss) <= 1_000_000
            and np.all((0 <= v.c) & (v.c <= 8 * len(v.loss)))
            and np.all((0 <= v.u) & (v.u <= len(v.loss))),
            "invalid projection",
        )
        require(
            v.sites.shape == (225,)
            and v.sites.dtype == bool
            and v.bands.shape == (len(v.loss), 225, 2)
            and v.features.shape == (len(v.loss), 98)
            and v.loss.shape[1:] == (12,)
            and v.loss.dtype.kind in "iu"
            and np.all((0 <= v.loss) & (v.loss <= MAX_COST))
            and v.features.dtype.kind in "iu"
            and np.all((0 <= v.features) & (v.features <= 3600))
            and v.bands.dtype == np.uint8
            and np.all(v.bands[:, :, 0] <= v.bands[:, :, 1])
            and v.bands.max() <= 16,
            "invalid training reference",
        )
        return v

    def project(self, forecast):
        require(np.all(forecast.active), "empty prediction")
        active = np.flatnonzero(self.rows.active)
        score = forecast.n[:, None] * self.c[active] - forecast.h @ self.u[active].T
        return active[score.argmax(axis=1)]

    def keep(self, arm):
        if arm == Arm.HISTOGRAM:
            return np.zeros(225, bool)
        if arm == Arm.SITES:
            return self.sites
        return None


def choose(bundle, bands, student, arm):
    if student is None:
        return np.full(len(bands), bundle.fallback, np.int64)
    score = predict(bands, student, bundle.keep(arm))
    if arm == Arm.PRICE:
        return bundle.project(rounded(score))
    return select(score, bundle.rows.active)


@dataclass
class FitData:
    bundle: Bundle
    q: Questions
    target: np.ndarray
    groups: np.ndarray
    tune: np.ndarray
    actual: np.ndarray

    def for_arm(self, arm):
        x = encode(self.bundle.bands, self.bundle.keep(arm))
        if arm == Arm.PRICE:
            return Training(x, self.bundle.loss / MAX_COST, np.ones(12, bool), self.q)
        return Training(x, self.target, self.bundle.rows.active, self.q)

    def save(self, path):
        self.bundle.save(path / "deploy" / "prices.npz")
        np.savez(
            path / "training.npz", self.target, self.groups, self.tune, self.actual
        )
        np.savez(path / "questions.npz", **vars(self.q))

    @classmethod
    def load(cls, path):
        with np.load(path / "questions.npz", allow_pickle=False) as archive:
            q = Questions(**archive)
        return cls(
            Bundle.load(path / "deploy" / "prices.npz"),
            q,
            *arrays(path / "training.npz"),
        )


@dataclass(frozen=True)
class Setting:
    arm: Arm
    ranking: bool
    rate: int
    aux: int
    seed: int
    steps: int = 2400

    @property
    def id(self):
        return (
            100000 * int(self.arm)
            + 10000 * int(self.ranking)
            + 1000 * self.rate
            + 100 * self.aux
            + self.seed
        )

    @property
    def key(self):
        return self.ranking, self.rate, self.aux

    @property
    def model(self):
        return int(self.arm) * 100 + self.seed


@dataclass
class Result:
    setting: Setting
    total: int
    failed: bool
    cpu: float
    wall: float
    inference_cpu: float
    inference_wall: float

    def row(self):
        s = self.setting
        return (
            s.id,
            s.arm,
            s.seed,
            s.ranking,
            s.rate,
            s.aux,
            s.steps,
            self.total,
            self.failed,
            self.cpu,
            self.wall,
            self.inference_cpu,
            self.inference_wall,
        )


def main_grid():
    return [
        Setting(arm, r, k, 0, seed)
        for arm in (Arm.DIRECT, Arm.PRICE)
        for r in ([False, True] if arm == Arm.DIRECT else [False])
        for k in range(3)
        for seed in SEEDS
    ]


def predictive_grid(direct):
    return [
        Setting(a, direct.ranking, direct.rate, k, s)
        for a in Arm
        if Arm.JOINT <= a <= Arm.SPREAD
        for k in range(1, 4)
        for s in SEEDS
    ]


def extra_grid(direct, joint, steps):
    return [
        Setting(
            a,
            direct.ranking,
            direct.rate,
            joint.aux if a.auxiliary else 0,
            s,
            steps if a == Arm.EXTENDED else 2400,
        )
        for a in Arm
        if a >= Arm.BLANK
        for s in SEEDS
    ]


def select_setting(results, arm):
    eligible = sorted(
        [r for r in results if r.setting.arm == arm], key=lambda r: r.setting.id
    )
    require(eligible, "missing arm")
    setting = eligible[0].setting
    if arm in (Arm.DIRECT, Arm.PRICE):
        planned = [s for s in main_grid() if s.arm == arm]
    elif arm <= Arm.SPREAD:
        planned = [s for s in predictive_grid(setting) if s.arm == arm]
    else:
        planned = [
            Setting(arm, setting.ranking, setting.rate, setting.aux, s, setting.steps)
            for s in SEEDS
        ]
    require(
        [r.setting for r in eligible] == planned,
        "incomplete or duplicated tuning round",
    )
    sums = {}
    for result in eligible:
        k = result.setting.key
        sums[k] = sums.get(k, 0) + result.total
    return min(planned, key=lambda s: (-sums[s.key], s.key, s.seed))


def matched_steps(direct, joint):
    require(
        len(direct) == len(joint) == 5
        and np.isfinite([direct, joint]).all()
        and min(*direct, *joint) > 0,
        "optimizer times",
    )
    return max(2400, ceil(2400 * median(joint) / median(direct)))


def spectrum(x, w):
    """Ascending eigenvalues and entropy effective rank for a population."""
    centered = x - x[0]
    center = centered - w @ centered
    values = np.maximum(0, np.linalg.eigvalsh(center.T @ (w[:, None] * center)))
    if values.sum() == 0:
        return values, 0.0
    p = values[values > 0] / values.sum()
    return values, float(np.exp(-np.dot(p, np.log(p))))


def within(x, w, draw):
    """Mean squared variation over readings, holding every other input fixed."""
    if len(draw) == 0:
        return 0.0
    _, first, back = np.unique(draw, return_index=True, return_inverse=True)
    x = x - x[first[back]]
    total = np.bincount(back, weights=w)
    mean = np.zeros((len(total), x.shape[1]))
    np.add.at(mean, back, x * w[:, None])
    return float(
        (w[:, None] * (x - mean[back] / total[back, None]) ** 2).sum() / x.shape[1]
    )


def diagnostic(data, training, arm, net, norm, path):
    """One deterministic orientation per fitting draw. Compute variation by type."""
    rows = []

    def record(stage, axis, key, x, w, draw, residual=None, zero=None):
        w = w / w.sum()
        values, rank = spectrum(x, w)
        variation = within(x, w, draw) if stage == 2 else -1.0
        null = float(w[zero].sum()) if zero is not None else -1.0
        err = miss = -1.0
        if residual is not None:
            e = (residual**2).mean(axis=1)
            err = w @ e
            if null > 0:
                miss = (w[zero] @ e[zero]) / null
        rows.append(
            (
                stage,
                axis,
                key,
                len(x),
                x.shape[1],
                values.sum(),
                rank,
                variation,
                null,
                err,
                miss,
                *values,
                *([-1.0] * (32 - len(values))),
            )
        )

    def slices(groups, masks=None):
        yield 0, np.ones(len(groups), bool)
        for j in (0, 1):
            for k in np.unique(groups[:, j]):
                yield int(k) + 10 * j, groups[:, j] == k
        if masks is not None:
            for m in np.unique(masks):
                yield 100 + int(m), masks == m

    z = np.tanh(training.x @ net.weight + net.bias)
    if arm == Arm.HISTOGRAM:
        same(
            z[training.q.pair[:, 0]],
            z[training.q.pair[:, 1]],
            "histogram leaked an edit",
        )
    for key, ix in slices(data.groups):
        record(0, 0, key, z[ix], np.ones(ix.sum()), None)
    penalties = []
    if arm.auxiliary:
        q = data.q
        count = len(q.pair)
        stream = Streams(23020)
        forecast = batch(
            training,
            np.arange(count),
            stream.flip.integers(2, size=(count, 2)),
            stream.shuffle.integers(2, size=count),
            arm,
        )
        _, _, info = loss(net, forecast, arm, False, 0.0, norm)
        for stage, (entry, topic) in enumerate(
            ((info.cold, forecast.cold), (info.mixed, forecast.mixed)), 1
        ):
            if topic is None:
                continue
            penalties.append(
                (stage, entry.error, entry.prediction_penalty, entry.target_penalty)
            )
            grouping = data.groups[q.pair[topic.draw, 0]]
            for key, ix in slices(grouping, q.settings[topic.draw, 0]):
                w = topic.weight[ix]
                ids = topic.draw[ix]
                null = ~topic.raw[ix].any(axis=1)
                err = entry.residual[ix] if entry.residual is not None else None
                record(stage, 1, key, entry.x[ix], w, ids, err, null)
                if entry.target is not None:
                    record(stage, 2, key, entry.target[ix], w, ids, None, null)
    write(
        path / "diagnostics.tsv",
        "stage axis group n dimension variance rank conditional null error null_error "
        + " ".join(f"eig{j}" for j in range(32)),
        rows,
    )
    write(path / "penalties.tsv", "stage prediction spread target", penalties)


def train(data, setting, base):
    """One trajectory. Preserve failures, deploy only the student or a declared fallback."""
    path = Path(base) / str(setting.id)
    path.mkdir()
    arm = setting.arm
    training = data.for_arm(arm)
    stream = Streams(setting.seed)
    net = initial(setting.seed, arm)
    steps = setting.steps
    opt = Adam(net)
    curve = np.zeros((steps, 8), np.float64)
    failed = False
    n = 0
    start_cpu = time.process_time()
    start_wall = time.perf_counter()
    cpu = wall = test_cpu = test_wall = None
    try:
        norm = scales(net, training.q, arm)
        np.savez(path / "scale.npz", *norm)
        if any(not np.isfinite(v).all() or np.any(np.asarray(v) <= 0) for v in norm):
            raise FloatingPointError("invalid scale on fitting")
        start_cpu = time.process_time()
        start_wall = time.perf_counter()
        with np.errstate(over="raise", invalid="raise", divide="raise"):
            for i in range(steps):
                group = sample(stream, training, arm)
                value, gradient, components = loss(
                    net, group, arm, setting.ranking, WEIGHTS[setting.aux], norm
                )
                opt.step(net, gradient, RATES[setting.rate])
                curve[i, :2] = value, components.direct
                for j, term in ((2, components.cold), (5, components.mixed)):
                    if term is not None:
                        curve[i, j : j + 3] = (
                            term.error,
                            term.prediction_penalty,
                            term.target_penalty,
                        )
                n = i + 1
        cpu = time.process_time() - start_cpu
        wall = time.perf_counter() - start_wall
        if not all(np.isfinite(p).all() for p in net):
            raise FloatingPointError("invalid final parameters")
        diagnostic(data, training, arm, net, norm, path)
        p0, t0 = time.process_time(), time.perf_counter()
        chosen = choose(data.bundle, data.tune, net[:4], arm)
        test_cpu, test_wall = time.process_time() - p0, time.perf_counter() - t0
        np.savez(path / "student.npz", *net[:4])
    except (FloatingPointError, np.linalg.LinAlgError, OverflowError) as err:
        if cpu is None:
            cpu = time.process_time() - start_cpu
            wall = time.perf_counter() - start_wall
        failed = True
        (path / "failure.txt").write_text(
            f"After {n} updates. {type(err).__name__}. {err}\n"
        )
        chosen = choose(data.bundle, data.tune, None, arm)
        test_cpu = test_wall = 0.0
    np.savez(path / "weights.npz", *net)
    np.save(path / "messages.npy", chosen)
    np.save(path / "curve.npy", curve[:n])
    require(np.all(data.bundle.rows.active[chosen]), "inactive tuning code")
    total = int(data.actual[np.arange(len(chosen)), chosen].sum())
    return Result(setting, total, failed, cpu, wall, test_cpu, test_wall)
