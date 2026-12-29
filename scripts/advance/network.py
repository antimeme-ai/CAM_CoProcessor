"""A single-band encoder with optional training-only prediction tasks."""

from dataclasses import dataclass
from enum import IntEnum
from math import sqrt, tanh
from typing import NamedTuple

import numpy as np

from .data import require
from .questions import Questions


class Arm(IntEnum):
    DIRECT = 1
    PRICE = 2
    JOINT = 3
    RAW = 4
    FULL = 5
    FIXED = 6
    SHUFFLED = 7
    SPREAD = 8
    BLANK = 9
    CONDITIONAL = 10
    ADMISSION = 11
    BLIND = 12
    HISTOGRAM = 13
    SITES = 14
    EXTENDED = 15

    @property
    def auxiliary(self):
        return Arm.JOINT <= self <= Arm.BLIND

    @property
    def teacher(self):
        return self.auxiliary and self not in (Arm.RAW, Arm.FULL, Arm.SPREAD)


def edits(fitting):
    require(len(fitting) % 4 == 0, "whole fitting parents required")
    s = fitting.reshape(-1, 4, 225, 2)
    return (s != s[:, :1]).any(axis=(0, 1, 3))


def encode(grids, keep=None):
    """Fixed feature order. An optional fitting mask marks unsorted sites."""
    require(
        grids.ndim == 3
        and grids.shape[1:] == (225, 2)
        and grids.dtype.kind in "iu"
        and np.all(grids[:, :, 0] <= grids[:, :, 1])
        and grids.min() >= 0
        and grids.max() <= 16,
        "invalid bands",
    )
    if keep is not None:
        require(keep.dtype == bool and keep.shape == (225,), "wrong feature mask")
        grids = grids.copy()
        sites = grids[:, ~keep]
        order = np.lexsort((sites[:, :, 1], sites[:, :, 0]))
        grids[:, ~keep] = np.take_along_axis(sites, order[:, :, None], axis=1)
    return np.concatenate((grids / 16, grids > 0), axis=2).reshape(len(grids), 900)


def ordered(x, w, b):
    """Use one rounded multiply then add, in order, even in a batch."""
    out = np.zeros((len(x), len(b)), np.float64)
    with np.errstate(over="raise", invalid="raise"):
        for feature, weights in zip(x.T, w, strict=True):
            out += feature[:, None] * weights
        out += b
    if not np.isfinite(out).all():
        raise FloatingPointError("nonfinite dot product")
    return out


def predict(grids, student, keep=None):
    w, b, r, t = student
    require(
        w.shape == (900, 32)
        and b.shape == (32,)
        and r.shape in ((32, 8), (32, 12))
        and t.shape == (r.shape[1],),
        "student shape",
    )
    x = encode(grids, keep)
    h = ordered(x, w, b)
    z = np.fromiter(map(tanh, h.flat), np.float64, h.size).reshape(h.shape)
    return ordered(z, r, t)


def select(scores, active):
    require(
        active.dtype == bool
        and active.any()
        and scores.ndim == 2
        and scores.shape[1:] == active.shape,
        "no active score",
    )
    if not (
        np.isfinite(scores).all()
        and (scores >= -(2.0**31)).all()
        and (scores < 2.0**31).all()
    ):
        raise FloatingPointError("invalid score key")
    codes = np.flatnonzero(active)
    keys = np.rint(scores[:, codes] * (2.0**32)).astype(np.int64)
    return codes[keys.argmax(axis=1)]


class Network(NamedTuple):
    weight: np.ndarray
    bias: np.ndarray
    head: np.ndarray
    offset: np.ndarray
    bridge: np.ndarray
    intercept: np.ndarray
    out: np.ndarray
    a: np.ndarray
    b: np.ndarray

    def zeros(self):
        return Network(*(np.zeros_like(x) for x in self))


class Streams:
    def __init__(self, seed):
        init, self.draw, self.flip, self.shuffle = [
            np.random.Generator(np.random.PCG64(s))
            for s in np.random.SeedSequence(seed).spawn(4)
        ]
        self.init = init


def initial(seed, arm):
    rng = Streams(seed).init

    def matrix(n, m):
        limit = sqrt(6 / (n + m))
        return rng.uniform(-limit, limit, size=(n, m))

    def empty():
        return np.empty(0)

    classes = 12 if arm == Arm.PRICE else 8
    student = (matrix(900, 32), np.zeros(32), matrix(32, classes), np.zeros(classes))
    predictor = (
        (matrix(50, 32), np.zeros(32), matrix(32, 32 if arm == Arm.FULL else 4))
        if arm.auxiliary
        else (empty(), empty(), empty())
    )
    if arm.teacher:
        mapping = matrix(32, 8), matrix(8, 4)
    elif arm == Arm.RAW:
        mapping = matrix(4, 8), matrix(8, 32)
    else:
        mapping = empty(), empty()
    return Network(*student, *predictor, *mapping)


@dataclass
class Training:
    x: np.ndarray
    y: np.ndarray
    active: np.ndarray
    q: Questions


@dataclass
class Topic:
    draw: np.ndarray
    paths: np.ndarray
    raw: np.ndarray
    weight: np.ndarray


@dataclass
class Batch:
    x: np.ndarray
    y: np.ndarray
    active: np.ndarray
    cold: Topic | None
    mixed: Topic | None


def sample(streams, data, arm, size=128):
    return batch(
        data,
        streams.draw.integers(len(data.q.pair), size=size),
        streams.flip.integers(2, size=(size, 2)),
        streams.shuffle.integers(2, size=size),
        arm,
    )


def batch(data, indices, flip, shuffle, arm):
    """Orient the physical pair and both first actions independently each draw."""
    q = data.q
    size = len(indices)
    flip = np.asarray(flip, dtype=np.int64)
    shuffle = np.asarray(shuffle, dtype=np.int64)
    require(
        flip.shape == (size, 2)
        and shuffle.shape == (size,)
        and not (np.any(flip & ~1) or np.any(shuffle & ~1)),
        "invalid draw signs",
    )
    sibling_order = np.arange(2) ^ flip[:, :1]
    path_order = np.arange(2) ^ flip[:, 1:]
    ids = q.pair[indices[:, None], sibling_order].ravel()
    answer = Batch(data.x[ids], data.y[ids], data.active, None, None)
    if not arm.auxiliary:
        return answer
    # Only the target changes sign in Shuffled. Its branches stay together.
    signs = 1 - 2 * flip[:, 0]
    if arm == Arm.SHUFFLED:
        signs *= 1 - 2 * shuffle
    if arm != Arm.CONDITIONAL:
        raw = q.cold[indices[:, None], path_order] * signs[:, None, None]
        paths = q.q0[indices[:, None], path_order]
        answer.cold = Topic(
            np.repeat(np.arange(size), 2),
            paths.reshape(-1, 1, 18),
            raw.reshape(-1, 32),
            np.full(2 * size, 0.5 / size),
        )
    if arm != Arm.BLANK:
        i, j = np.nonzero(q.mass[indices])
        base = indices[i]
        sign = signs[i] * (1 - 2 * flip[i, 1])
        paths = q.q1[base[:, None], j[:, None], path_order[i]]
        if arm == Arm.BLIND:
            paths[:, :, 17] = 0
        answer.mixed = Topic(
            i, paths, q.mixed[base, j] * sign[:, None], q.mass[base, j] / size
        )
    if arm == Arm.ADMISSION:
        answer.cold.raw[:, 16:] = 0
        answer.mixed.raw[:, 16:] = 0
    return answer


def scales(net, q, arm):
    if arm not in (Arm.RAW, Arm.FULL, Arm.FIXED):
        return 1.0, 1.0

    def rms(y, prob):
        if arm == Arm.FIXED:
            y = np.tanh(y @ net.a) @ net.b
        v = (y**2 * prob[:, :, None]).sum(axis=(0, 1)) / len(y)
        return np.sqrt(v if arm == Arm.FIXED else v.mean())

    return rms(q.cold, np.full(q.cold.shape[:2], 0.5)), rms(q.mixed, q.mass)


def supervise(score, y, active, ranking):
    """Direct score or weighted within-job logistic comparisons including ties."""
    s = score[:, active]
    t = y[:, active]
    out = np.zeros_like(score)
    if not ranking:
        d = s - t
        out[:, active] = 2 * d / d.size
        return float(np.mean(d * d)), out
    i, j = np.triu_indices(s.shape[1], 1)
    require(len(i) > 0, "no active pairs")
    gap = t[:, i] - t[:, j]
    argument = np.sign(gap) * (s[:, j] - s[:, i])
    value = np.mean(abs(gap) * np.logaddexp(0.0, argument))
    slope = gap * np.exp(-np.logaddexp(0.0, -argument)) / gap.size
    # The same code occurs in several pairs.
    grad = np.zeros_like(s)
    for k, (a, b) in enumerate(zip(i, j, strict=True)):
        grad[:, a] -= slope[:, k]
        grad[:, b] += slope[:, k]
    out[:, active] = grad
    return float(value), out


def spread(x, w):
    """Weighted population covariance and ordered off-diagonal penalty."""
    z = x - w @ x
    c = z.T @ (w[:, None] * z)
    std = np.sqrt(np.diag(c) + 1e-4)
    np.fill_diagonal(c, 0)
    value = np.maximum(0, 1 - std).mean() + np.sum(c * c) / 100
    derivative = z @ (4 * c / 100) - z * ((std < 1) / std / len(std))
    return float(value), w[:, None] * derivative


@dataclass
class Term:
    x: np.ndarray
    target: np.ndarray | None
    residual: np.ndarray | None
    error: float
    prediction_penalty: float
    target_penalty: float

    @property
    def total(self):
        return self.error + self.prediction_penalty + self.target_penalty


@dataclass
class Losses:
    direct: float
    cold: Term | None = None
    mixed: Term | None = None


def _term(net, topic, arm, norm, weight, z, dz, g):
    """Run the same predictor on the two or four cells, then difference."""
    n, k = topic.paths.shape[:2]
    joined = np.empty((n, 2, k, 50))
    joined[:, :, :, :32] = z.reshape(-1, 2, 32)[topic.draw, :, None, :]
    joined[:, :, :, 32:] = topic.paths[:, None, :, :]
    inp = joined.reshape(-1, 50)
    code = np.tanh(inp @ net.bridge + net.intercept)
    raw = (code @ net.out).reshape(n, 2, k, -1)
    # Subtract siblings first so a zero sibling contrast stays exactly zero.
    x = raw[:, 0, 0] - raw[:, 1, 0]
    if k == 2:
        x -= raw[:, 0, 1] - raw[:, 1, 1]
    mass = topic.weight
    px, dx = (0.0, np.zeros_like(x)) if arm == Arm.FULL else spread(x, mass)
    target = residual = None
    error = pt = 0.0
    if arm != Arm.SPREAD:
        # A zero fitting scale remains visible in the diagnostic.
        divisor = np.where(np.asarray(norm) > 0, norm, 1.0)
        if arm.teacher:
            hidden = np.tanh(topic.raw @ net.a)
            target = (hidden @ net.b) / divisor
        else:
            target = topic.raw / divisor
        if arm == Arm.RAW:
            hidden = np.tanh(x @ net.a)
            residual = hidden @ net.b - target
        else:
            residual = x - target
        error = float(np.sum(mass[:, None] * residual**2) / residual.shape[1])
        dy = 2 * mass[:, None] * residual / residual.shape[1]
        if arm == Arm.RAW:
            g.b[:] += weight * (hidden.T @ dy)
            dh = (dy @ net.b.T) * (1 - hidden**2)
            g.a[:] += weight * (x.T @ dh)
            dx += dh @ net.a.T
        else:
            dx += dy
            if arm.teacher and arm != Arm.FIXED:
                pt, dt = spread(target, mass)
                dt -= dy
                g.b[:] += weight * (hidden.T @ dt)
                dh = (dt @ net.b.T) * (1 - hidden**2)
                g.a[:] += weight * (topic.raw.T @ dh)
    signed = (
        np.array([[1.0], [-1.0]]) if k == 1 else np.array([[1.0, -1.0], [-1.0, 1.0]])
    )
    df = (weight * dx[:, None, None, :] * signed[:, :, None]).reshape(-1, x.shape[1])
    g.out[:] += code.T @ df
    dc = (df @ net.out.T) * (1 - code**2)
    g.bridge[:] += inp.T @ dc
    g.intercept[:] += dc.sum(axis=0)
    # Repeated branches and both blank paths contribute to the same draw.
    d = (dc @ net.bridge[:32].T).reshape(n, 2, k, 32).sum(axis=2)
    np.add.at(dz.reshape(-1, 2, 32), topic.draw, d)
    return Term(x, target, residual, error, px, pt)


def loss(net, sample, arm, ranking, lam, scale):
    z = np.tanh(sample.x @ net.weight + net.bias)
    pred = z @ net.head + net.offset
    direct, dy = supervise(pred, sample.y, sample.active, ranking)
    g = net.zeros()
    g.head[:] = z.T @ dy
    g.offset[:] = dy.sum(axis=0)
    dz = dy @ net.head.T
    result = Losses(direct)
    total = direct
    if arm.auxiliary:
        coefficient = lam if arm in (Arm.BLANK, Arm.CONDITIONAL) else lam / 2
        if sample.cold is not None:
            result.cold = _term(net, sample.cold, arm, scale[0], coefficient, z, dz, g)
            total += coefficient * result.cold.total
        if sample.mixed is not None:
            result.mixed = _term(
                net, sample.mixed, arm, scale[1], coefficient, z, dz, g
            )
            total += coefficient * result.mixed.total
    dt = dz * (1 - z * z)
    g.weight[:] = sample.x.T @ dt
    g.bias[:] = dt.sum(axis=0)
    if not np.isfinite(total):
        raise FloatingPointError("nonfinite loss")
    return total, g, result


class Adam:
    """One simultaneous gradient snapshot for the student and any learned auxiliaries."""

    def __init__(self, net):
        self.m = net.zeros()
        self.v = net.zeros()
        self.t = 0

    def step(self, net, grad, rate):
        self.t += 1
        a = rate / (1 - 0.9**self.t)
        b = 1 / (1 - 0.999**self.t)
        for p, g, m, v in zip(net, grad, self.m, self.v, strict=True):
            if not p.size:
                continue
            m *= 0.9
            m += 0.1 * g
            v *= 0.999
            v += 0.001 * (g * g)
            p -= a * m / (np.sqrt(b * v) + 1e-8)
