"""CPU intervention ranking. Only the four student layers cross into deployment."""

from dataclasses import dataclass
from enum import IntEnum
from math import sqrt
from pathlib import Path
from typing import NamedTuple

import numpy as np


class Arm(IntEnum):
    DIRECT = 11
    RANKING = 12
    JOINT = 13
    RAW = 14
    FROZEN = 15
    BLIND = 16
    SHUFFLED = 17


_STEPS = 2400
_BATCH = 128
_BLOCK = 16384
_SHAPES = ((12, 12), (21, 24), (24, 4), (4, 1))
_HEADER = b"CAMNET01"
_BYTES = len(_HEADER) + 8 * sum((inputs + 1) * outputs for inputs, outputs in _SHAPES)


def _integers(a):
    a = np.asarray(a)
    if a.ndim != 1 or a.dtype.kind not in "iu":
        raise ValueError("expected a vector of integers")
    return a


def _features(a, width):
    a = np.asarray(a, dtype=np.float64)
    if a.ndim != 2 or a.shape[1] != width:
        raise ValueError(f"expected a matrix with {width} columns")
    return a


def _offsets(a, rows, end):
    a = _integers(a).astype(np.intp, copy=False)
    if len(a) != rows + 1 or a[0] != 0 or a[-1] != end or np.any(a[1:] <= a[:-1]):
        raise ValueError("offsets must partition the rows into nonempty groups")
    return a


def _finite(*values):
    if any(not np.isfinite(a).all() for a in values):
        raise FloatingPointError("nonfinite neural input, parameter or output")


def _blocks(n):
    for start in range(0, n, _BLOCK):
        yield start, min(start + _BLOCK, n)


@dataclass(slots=True)
class Training:
    """Borrow the fitting arrays. Offsets index candidates, branches index readings."""

    x: np.ndarray
    u: np.ndarray
    sizes: np.ndarray
    offsets: np.ndarray
    declarations: np.ndarray
    branches: np.ndarray
    readings: np.ndarray
    masses: np.ndarray
    successor: np.ndarray

    def __post_init__(self):
        self.x = _features(self.x, 12)
        self.u = _features(self.u, 9)
        self.successor = _features(self.successor, 12)
        self.sizes = _integers(self.sizes).astype(np.intp, copy=False)
        self.declarations = _integers(self.declarations)
        self.readings = _integers(self.readings)
        self.masses = _integers(self.masses)
        s, m, b = len(self.x), len(self.u), len(self.successor)
        if not s or len(self.sizes) != s or len(self.declarations) != m:
            raise ValueError("missing state or candidate records")
        if len(self.readings) != b or len(self.masses) != b:
            raise ValueError("missing branch records")
        if self.sizes.min() < 1 or self.sizes.max() > 8:
            raise ValueError("expected one to eight surviving bodies")
        self.offsets = _offsets(self.offsets, s, m)
        self.branches = _offsets(self.branches, m, b)
        _finite(self.x)
        # Keep scratch space bounded even on catalogues with millions of candidates.
        for i, j in _blocks(m):
            count = self.sizes[np.searchsorted(self.offsets[1:], np.arange(i, j), side="right")]
            if np.any(self.declarations[i:j] > count) or self.declarations[i:j].min() < 0:
                raise ValueError("declaration count outside support")
            if np.any(np.diff(self.branches[i:j + 1]) > count):
                raise ValueError("too many readings")
            p, q = self.branches[i], self.branches[j]
            _finite(self.u[i:j], self.successor[p:q])
            masses, readings = self.masses[p:q], self.readings[p:q]
            if masses.min() < 1 or masses.max() > 8 or readings.min() < 0 or readings.max() > 16:
                raise ValueError("invalid branch mass or reading")
            starts = self.branches[i:j] - p
            if np.any(np.add.reduceat(masses, starts, dtype=np.int64) != count):
                raise ValueError("branch masses do not sum to support size")
            bad_order = readings[1:] <= readings[:-1]
            bad_order[starts[1:] - 1] = False
            if bad_order.any():
                raise ValueError("readings must increase within a candidate")


class Layer(NamedTuple):
    weight: np.ndarray
    bias: np.ndarray

    def __call__(self, x):
        return x @ self.weight + self.bias

    def copy(self):
        return Layer(self.weight.copy(), self.bias.copy())


def _initialize(arm, seed):
    rng = np.random.default_rng([seed, 3])

    def layer(inputs, outputs):
        radius = sqrt(6 / (inputs + outputs))
        return Layer(rng.uniform(-radius, radius, size=(inputs, outputs)), np.zeros(outputs))

    layers = tuple(layer(*shape) for shape in _SHAPES)
    if arm in (Arm.DIRECT, Arm.RANKING):
        return layers, None
    teacher = None if arm == Arm.RAW else layers[0].copy()
    return layers + (layer(5, 16), layer(16, 12)), teacher


class Schedule(NamedTuple):
    states: np.ndarray
    reps: np.ndarray
    pairs: tuple[np.ndarray, np.ndarray] | None
    shuffle: np.ndarray | None


def _unrank(labels, ranks):
    """Enumerate strict pairs by lower label, then lower member, then higher member."""
    counts = np.bincount(labels.astype(np.intp, copy=False))
    end = np.cumsum(counts)
    higher = len(labels) - end
    stops = np.cumsum(counts * higher)
    level = np.searchsorted(stops, ranks, side="right")
    offset = ranks - (stops - counts * higher)[level]
    order = np.argsort(labels, kind="stable")
    return (order[(end - counts)[level] + offset // higher[level]],
            order[end[level] + offset % higher[level]])


def _strict_pairs(data, states, rng):
    # Once per sampled state. No candidate-by-candidate comparison matrix.
    left, right = np.empty_like(states), np.empty_like(states)
    order = np.argsort(states, kind="stable")
    ends = np.cumsum(np.bincount(states))
    start = 0
    for state, end in enumerate(ends):
        if start == end:
            continue
        take = order[start:end]
        start = end
        a, b = data.offsets[state:state + 2]
        labels = data.declarations[a:b].astype(np.intp, copy=False)
        counts = np.bincount(labels)
        n_pairs = ((b - a) ** 2 - counts @ counts) // 2
        if n_pairs:
            low, high = _unrank(labels, rng.integers(n_pairs, size=len(take)))
            left[take], right[take] = low + a, high + a
        else:
            left[take] = right[take] = a  # one masked comparison per all-tied draw
    return left, right


def _sample(data, arm, seed):
    # Each live body has one ticket. All arms get the same draws, including
    # a common set of representatives for comparing bottleneck diagnostics.
    ends = np.cumsum(data.sizes)
    tickets = np.random.default_rng([seed, 0]).integers(ends[-1], size=_STEPS * _BATCH)
    states = np.searchsorted(ends, tickets, side="right")
    reps = np.random.default_rng([seed, 1]).integers(data.offsets[states], data.offsets[states + 1])
    pairs = shuffle = None
    if arm == Arm.RANKING:
        pairs = _strict_pairs(data, states, np.random.default_rng([seed, 2]))
    if arm == Arm.SHUFFLED:
        rng = np.random.default_rng([seed, 4])
        shuffle = np.arange(len(data.u))
        for a, b in zip(data.offsets[:-1], data.offsets[1:]):
            rng.shuffle(shuffle[a:b])
    return Schedule(states, reps, pairs, shuffle)


class Auxiliary(NamedTuple):
    rows: np.ndarray
    reading: np.ndarray
    weight: np.ndarray
    target: np.ndarray


class Batch(NamedTuple):
    x: np.ndarray
    u: np.ndarray
    labels: np.ndarray
    aux: Auxiliary | None


def _auxiliary(data, candidates, sizes, arm, teacher):
    starts = data.branches[candidates]
    counts = data.branches[candidates + 1] - starts
    rows = np.repeat(np.arange(len(counts)), counts)
    indices = np.arange(len(rows)) + (starts - np.cumsum(counts) + counts)[rows]
    reading = (np.zeros(len(rows)) if arm == Arm.BLIND else data.readings[indices] / 16.0)
    # The successor of a hypothetical reading is a training-only, detached target.
    # Its probability is group size divided by the current support size.
    weight = data.masses[indices] / sizes[rows]
    next_x = data.successor[indices]
    target = next_x if arm == Arm.RAW else np.tanh(teacher(next_x))
    return Auxiliary(rows, reading, weight, target)


def _batch(data, schedule, start, end, arm, teacher):
    states = schedule.states[start:end]
    candidates = schedule.reps[start:end]
    aux = None
    if arm == Arm.RANKING:
        states = np.tile(states, 2)
        candidates = np.concatenate([a[start:end] for a in schedule.pairs])
    elif arm != Arm.DIRECT:
        source = candidates if schedule.shuffle is None else schedule.shuffle[candidates]
        aux = _auxiliary(data, source, data.sizes[states], arm, teacher)
    return Batch(data.x[states], data.u[candidates],
                 data.declarations[candidates] / data.sizes[states], aux)


def _forward(layers, x, u):
    encoder, combine, project, readout = layers[:4]
    joined = np.column_stack((np.tanh(encoder(x)), u))
    hidden = np.tanh(combine(joined))
    p = project(hidden)
    # Fixed scalar reduction across batch tails and equal rows.
    score = np.sum(p * readout.weight[:, 0], axis=1) + readout.bias[0]
    return score, p, hidden, joined


def _predict_aux(layers, p, aux):
    inputs = np.column_stack((p[aux.rows], aux.reading))
    hidden = np.tanh(layers[4](inputs))
    return layers[5](hidden) - aux.target, hidden, inputs


def _pair_loss(scores, active):
    n = len(active)
    gap = scores[:n] - scores[n:]
    loss = np.sum(np.logaddexp(0.0, gap) * active) / n
    delta = np.exp(-np.logaddexp(0.0, -gap)) * active / n
    return loss, np.concatenate((delta, -delta))


def _affine_grad(x, delta):
    return Layer(x.T @ delta, delta.sum(axis=0))


def _gradient(layers, batch, arm):
    """The teacher output is fixed. Reduce over readings before batch averaging."""
    x, u, labels, aux = batch
    score, p, hidden, joined = _forward(layers, x, u)
    n = len(x)
    if arm == Arm.RANKING:
        m = n // 2
        loss, delta = _pair_loss(score, labels[:m] < labels[m:])
        # Same-state identical rows have exactly cancelling derivatives even
        # on a contradictory strict pair. Preserve its log(2) loss.
        same = np.all(u[:m] == u[m:], axis=1)
        delta[:m][same] = delta[m:][same] = 0.0
    else:
        residual = score - labels
        loss = np.mean(residual * residual)
        delta = residual * (2 / n)
    readout = _affine_grad(p, delta[:, None])
    dp = delta[:, None] * layers[3].weight[:, 0]
    extra = ()
    if aux is not None:
        residual, h, inputs = _predict_aux(layers, p, aux)
        coeff = aux.weight[:, None] / (n * residual.shape[1])
        loss += np.sum(coeff * residual**2)
        output_delta = 2 * coeff * residual
        head_delta = (output_delta @ layers[5].weight.T) * (1 - h**2)
        extra = (_affine_grad(inputs, head_delta), _affine_grad(h, output_delta))
        np.add.at(dp, aux.rows, head_delta @ layers[4].weight[:4].T)
    dh = (dp @ layers[2].weight.T) * (1 - hidden**2)
    dx = (dh @ layers[1].weight[:12].T) * (1 - joined[:, :12]**2)
    projection = _affine_grad(hidden, dp)
    if arm == Arm.RANKING:
        # Both final biases add a common offset to all scores. Their exact
        # pair derivatives vanish. Adam would amplify tiny reduction errors.
        projection.bias.fill(0.0)
        readout.bias.fill(0.0)
    return loss, (_affine_grad(x, dx), _affine_grad(joined, dh), projection, readout) + extra


class _Adam:
    def __init__(self, layers):
        self.t = 0
        self.m = [np.zeros_like(a) for layer in layers for a in layer]
        self.v = [np.zeros_like(a) for layer in layers for a in layer]

    def step(self, layers, grad):
        self.t += 1
        lr = 0.001 / (1 - 0.9**self.t)
        bias = 1 - 0.999**self.t
        params = (a for layer in layers for a in layer)
        gradients = (a for layer in grad for a in layer)
        for p, g, m, v in zip(params, gradients, self.m, self.v, strict=True):
            m *= 0.9
            m += 0.1 * g
            v *= 0.999
            v += 0.001 * g**2
            p -= lr * m / (np.sqrt(v / bias) + 1e-8)


def _update(layers, grad, optimizer, teacher, arm):
    optimizer.step(layers, grad)
    if teacher is not None and arm != Arm.FROZEN:
        for target, online in zip(teacher, layers[0]):
            target *= 0.99
            target += 0.01 * online


class _Moments:
    """Combine centered population covariances without retaining all feature rows."""

    def __init__(self, width):
        self.mass = 0.0
        self.mean = np.zeros(width)
        self.m2 = np.zeros((width, width))

    def add(self, a, weights=None):
        # Subtract a reference before averaging so constant batches stay exact.
        centered = a - a[0]
        if weights is None:
            mass = len(a)
            offset = centered.mean(axis=0)
        else:
            mass = weights.sum()
            offset = weights @ centered / mass
        centered -= offset
        mean = a[0] + offset
        total = self.mass + mass
        drift = mean - self.mean
        self.m2 += np.outer(drift, drift) * (self.mass * mass / total)
        self.m2 += centered.T @ (centered if weights is None else weights[:, None] * centered)
        self.mean += drift * (mass / total)
        self.mass = total

    def result(self):
        covariance = self.m2 / self.mass
        _finite(covariance)
        spectrum = np.linalg.eigvalsh(covariance)
        positive = spectrum[spectrum > 0]
        if len(positive) == 0:
            return 0.0, 0.0
        p = positive / positive.sum()
        return float(np.trace(covariance)), float(np.exp(-p @ np.log(p)))


def _shuffle_rates(data, shuffle):
    """Measure fixed indices and identical bundles over every representative."""
    unchanged = same = 0
    for start, end in _blocks(len(data.u)):
        ids = np.arange(start, end)
        dest = shuffle[start:end]
        unchanged += np.count_nonzero(ids == dest)
        a, b = data.branches[ids], data.branches[dest]
        lengths = data.branches[ids + 1] - a
        equal = lengths == data.branches[dest + 1] - b
        for k in range(lengths.max()):
            live = equal & (k < lengths)
            i, j = a[live] + k, b[live] + k
            equal[live] = ((data.masses[i] == data.masses[j])
                           & (data.readings[i] == data.readings[j])
                           & np.all(data.successor[i] == data.successor[j], axis=1))
        same += np.count_nonzero(equal)
    return unchanged / len(data.u), same / len(data.u)


@dataclass(frozen=True, slots=True)
class Diagnostics:
    steps: int
    bottleneck_variance: float
    bottleneck_rank: float
    target_variance: float | None
    target_rank: float | None
    auxiliary_mse: float | None
    shuffle_identity: float | None
    shuffle_equal: float | None


def _diagnostics(data, schedule, arm, layers, teacher):
    # Revisit the common representative draws with the final encoder.
    features, targets = _Moments(4), _Moments(12)
    total_error = 0.0
    count = len(schedule.states)
    for i, j in _blocks(count):
        mode = Arm.DIRECT if arm == Arm.RANKING else arm
        batch = _batch(data, schedule, i, j, mode, teacher)
        score, p, _, _ = _forward(layers, batch.x, batch.u)
        _finite(score, p)
        features.add(p)
        if batch.aux is not None:
            aux = batch.aux
            targets.add(aux.target, aux.weight)
            residual, _, _ = _predict_aux(layers, p, aux)
            total_error += aux.weight @ np.mean(residual**2, axis=1)
    target_stats = (None, None)
    mse = None
    if targets.mass:
        target_stats = targets.result()
        mse = float(total_error / count)
        _finite(mse)
    shuffle_stats = (None, None)
    if schedule.shuffle is not None:
        shuffle_stats = _shuffle_rates(data, schedule.shuffle)
    return Diagnostics(_STEPS, *features.result(), *target_stats, mse, *shuffle_stats)


def quantize(scores):
    """Signed comparison keys matching the Rust binary64 ties-to-even contract."""
    with np.errstate(over="raise", invalid="raise"):
        keys = np.rint(np.asarray(scores, dtype=np.float64) * 100000000.0)
    _finite(keys)
    if np.any(np.abs(keys) > 2**53 - 1):
        raise FloatingPointError("score outside the range of comparison keys")
    return keys.astype(np.int64)


@dataclass(frozen=True, slots=True)
class Student:
    layers: tuple[Layer, ...]
    diagnostics: Diagnostics | None = None

    def __post_init__(self):
        if len(self.layers) != len(_SHAPES):
            raise ValueError("expected four inference layers")
        for (w, b), shape in zip(self.layers, _SHAPES):
            if w.shape != shape or b.shape != (shape[1],):
                raise ValueError("invalid inference dimensions")
            _finite(w, b)
            w.flags.writeable = False
            b.flags.writeable = False

    def _infer(self, x, u, offsets=None, *, features=False):
        x, u = _features(x, 12), _features(u, 9)
        if offsets is None:
            if len(x) != len(u):
                raise ValueError("expected one context row per intervention")
        else:
            offsets = _integers(offsets)
            if (len(offsets) != len(x) + 1 or offsets[0] != 0
                    or offsets[-1] != len(u) or np.any(offsets[1:] < offsets[:-1])):
                raise ValueError("invalid offer offsets")
        result = np.empty((len(u), 4) if features else len(u))
        with np.errstate(over="raise", invalid="raise"):
            for i, j in _blocks(len(u)):
                if offsets is None:
                    context = x[i:j]
                else:
                    indices = np.searchsorted(offsets[1:], np.arange(i, j), side="right")
                    context = x[indices]
                _finite(context, u[i:j])
                scores, p, _, _ = _forward(self.layers, context, u[i:j])
                _finite(scores, p)
                result[i:j] = p if features else scores
        return result

    def score(self, x_rows, u_rows):
        """Raw binary64 scores, one context row per representative."""
        return self._infer(x_rows, u_rows)

    def bottleneck(self, x_rows, u_rows):
        return self._infer(x_rows, u_rows, features=True)

    def score_catalogue(self, x, u, offsets):
        """Raw scores without expanding a state matrix to full catalogue size."""
        return self._infer(x, u, offsets)

    def to_bytes(self):
        return _HEADER + b"".join(a.astype("<f8", copy=False).tobytes()
                                  for layer in self.layers for a in layer)

    def export(self, path):
        Path(path).write_bytes(self.to_bytes())

    @classmethod
    def from_bytes(cls, payload):
        if len(payload) != _BYTES or not payload.startswith(_HEADER):
            raise ValueError("invalid intervention model size or header")
        values = np.frombuffer(payload, dtype="<f8", offset=len(_HEADER)).astype(np.float64)
        if not np.all(np.isfinite(values)):
            raise ValueError("nonfinite model weights")
        pos, layers = 0, []
        for shape in _SHAPES:
            mid = pos + shape[0] * shape[1]
            end = mid + shape[1]
            layers.append(Layer(values[pos:mid].reshape(shape), values[mid:end]))
            pos = end
        return cls(tuple(layers))


def load(path):
    with Path(path).open("rb") as f:
        return Student.from_bytes(f.read(_BYTES + 1))


def fit(data: Training, arm: Arm, seed: int) -> Student:
    """Run the predeclared schedule, then discard the optimizer and training heads."""
    arm = Arm(arm)
    layers, teacher = _initialize(arm, seed)
    schedule = _sample(data, arm, seed)
    optimizer = _Adam(layers)
    with np.errstate(over="raise", invalid="raise", divide="raise", under="ignore"):
        for i in range(0, _STEPS * _BATCH, _BATCH):
            batch = _batch(data, schedule, i, i + _BATCH, arm, teacher)
            loss, gradients = _gradient(layers, batch, arm)
            _finite(loss)
            _update(layers, gradients, optimizer, teacher, arm)
        diagnostics = _diagnostics(data, schedule, arm, layers, teacher)
    return Student(layers[:4], diagnostics)
