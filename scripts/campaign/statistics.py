"""Compare tasks with their own denominators, acquisition repeats and starts."""

from dataclasses import dataclass, fields
from functools import lru_cache

import numpy as np

from . import evaluate, logs, records, registry, scores, sealed
from .registry import CROSSED, FEES, Arm
from .streams import Purpose, stream

DRAWS = 10_000
_BASE = 10**12


@lru_cache(maxsize=6)
def weights(split, family, tasks):
    """Use one common set of task resamples across all paired contrasts."""
    rng = stream(Purpose.RESAMPLE, split, family, 0)
    ids = rng.integers(0, tasks, (DRAWS, tasks))
    index = ids + np.arange(DRAWS)[:, None] * tasks
    out = np.bincount(index.ravel(), minlength=DRAWS * tasks).reshape(DRAWS, tasks)
    out.flags.writeable = False
    return out


@dataclass(frozen=True)
class Paired:
    mean: np.ndarray
    low: np.ndarray
    high: np.ndarray
    wins: np.ndarray
    ties: np.ndarray
    losses: np.ndarray


def _integer(x):
    if x.dtype.kind not in "iuO" or not x.size or x.ndim != 2:
        raise ValueError("use a nonempty integer task by method array")
    if x.dtype == object:
        values = []
        for v in x.flat:
            if not isinstance(v, (int, np.integer)) or isinstance(v, (bool, np.bool_)):
                raise TypeError("exact integers required")
            values.append(int(v))
        return np.array(values, object).reshape(x.shape)
    return x.astype(object)


def _ends(x, den, w):
    """Exact counts in two limbs, including at a zero interval endpoint.

    Each component is nonnegative or signed integer valued and each of
    its weighted sums fits in 53 bits. This permits an exact matrix
    multiply even for large cumulative totals and a fast paired sort.
    """
    t, c = x.shape
    hi, lo = x // _BASE, x % _BASE
    if max(int(abs(hi).max()), _BASE) * t >= 2**53:
        raise OverflowError("bootstrap sample exceeds exact range")
    wf = w.astype(np.float64, copy=False)
    high = (wf @ hi.astype(float)).astype(np.int64)
    low = (wf @ lo.astype(float)).astype(np.int64)
    high += low // _BASE
    low %= _BASE
    order = np.lexsort((low, high), axis=0)
    ids = np.arange(c)

    def get(row):
        key = order[row], ids
        return high[key].astype(object) * _BASE + low[key].astype(object)

    def endpoint(p):
        j, r = divmod(p * (DRAWS - 1), 40)
        num = (40 - r) * get(j) + r * get(j + 1)
        return np.array(num / (den * 40 * t), float)

    return endpoint(1), endpoint(39)


def paired(numerators, den, resamples):
    """Task-level signed differences with an explicit shared denominator."""
    x = _integer(numerators)
    if (
        not isinstance(den, (int, np.integer))
        or den < 1
        or resamples.shape != (DRAWS, len(x))
        or resamples.dtype.kind not in "iu"
        or np.any(resamples < 0)
        or np.any(resamples > len(x))
        or np.any(resamples.sum(1) != len(x))
    ):
        raise ValueError("invalid paired task samples")
    den = int(den)
    low, high = _ends(x, den, resamples)
    mean = (x.sum(0) / (len(x) * den)).astype(float)
    return Paired(mean, low, high, (x > 0).sum(0), (x == 0).sum(0), (x < 0).sum(0))


def within(net, den):
    """Single method. Return sums standardized to three starts and two variances."""
    if (
        net.ndim != 3
        or not net.size
        or net.shape[1] not in (1, 3)
        or net.shape[2] not in (1, 3)
        or net.dtype != np.int64
        or not isinstance(den, (int, np.integer))
        or den < 1
    ):
        raise ValueError("expected tasks, one or three logs and one or three starts")
    limit = (2**63 - 1) // (3 * net.shape[1])
    if np.any(net < -limit) or np.any(net > limit):
        raise OverflowError("unsafe within-task cash aggregation")
    total = net.sum((1, 2)) * (3 // net.shape[2])
    # Center each group on integer inputs. Even the variance of three
    # identical floating-point values can be positive after rounding.
    per_log = net.sum(2)
    logs = (per_log - per_log[:, :1]) / (int(den) * net.shape[2])
    by_start = (net - net[:, :, :1]) / den
    return total, logs.var(1), by_start.var(2).mean(1)


def recovery(cash, direct, best):
    """Pooled share of the informed opportunity retained, no task exclusions."""
    q = _integer(cash)
    if np.any(q > q[:, best, None]):
        raise ValueError("exceeded the informed optimum")
    amounts = (q - q[:, direct, None]).sum(0)
    if amounts[best] == 0:
        return np.full(q.shape[1], np.nan)
    return (amounts / amounts[best]).astype(float)


def acquisition(m):
    """Map all deployment variants back to their paid training bill."""
    if m.source:
        return logs.Rule.FULL if m.source == CROSSED else logs.Rule(m.source)
    if m.arm == Arm.DIRECT:
        return logs.Rule.DIRECT
    if m.arm == Arm.ALWAYS:
        return logs.Rule.FULL
    return logs.Rule.PRODUCTIVE


@dataclass(frozen=True)
class Panel:
    cash: np.ndarray
    den: int
    initial: np.ndarray
    initial_den: int
    log_var: np.ndarray
    start_var: np.ndarray
    opportunity: int
    failures: np.ndarray


@dataclass(frozen=True)
class Cohort:
    sheet: evaluate.Sheet
    split: int
    family: int
    n: int
    tasks: int
    repeats: int

    @property
    def methods(self):
        return registry.methods(self.n)

    @property
    def samples(self):
        return weights(self.split, self.family, self.tasks)

    def panel(self, fee, draw):
        if draw not in (0, 1):
            raise ValueError("unknown deployment distribution")
        price = FEES.index(logs.price(fee))
        den = 2 * scores.DEN[draw]
        s = self.sheet
        by_task = (self.tasks, self.repeats, -1)
        costs = s.totals[:, :, 0] - s.totals[:, logs.Rule.PRODUCTIVE, 0, None]
        bills = costs.reshape(by_task).sum(1)
        items = []
        for m in self.methods:
            ids = sealed.where(self.n, m)
            net = s.half[:, price, draw][:, ids].reshape(by_task)
            total, log, init = within(net, den)
            fails = (~s.valid[:, ids]).reshape(by_task).sum((1, 2))
            items.append((total, bills[:, acquisition(m.model)], log, init, fails))
        cash, initial, log_var, start_var, failures = (
            np.column_stack(x) for x in zip(*items, strict=True)
        )
        return Panel(
            cash,
            den * 3 * self.repeats,
            initial,
            2 * self.repeats,
            log_var,
            start_var,
            (4, 8)[draw],
            failures,
        )


def gather(archive, family, n):
    """Validate one complete family and preserve task-major log order."""
    if not archive or family not in (0, 1):
        raise ValueError("expected a full acquisition family")
    panel = next(iter(archive)).panel
    if set(archive) != set(records.jobs(panel)):
        raise ValueError("incomplete or mixed release")
    groups = []
    ids = []
    for job in records.jobs(panel):
        if job.n == n and job.index // job.blocks == family:
            x = archive[job]
            x.validate(job)
            groups.append(x)
            ids.extend(job.ids.tolist())
    tasks = (12, 96, 1)[panel]
    split = int(panel == records.Panel.COMPARISON)
    repeats = 1 if panel == records.Panel.SMALL else 3
    if ids != [[split, family, i, j] for i, j in np.ndindex(tasks, repeats)]:
        raise ValueError("task repeats out of order or wrong budget")
    sheet = evaluate.Sheet(
        *(
            np.concatenate([getattr(s, key.name) for s in groups])
            for key in fields(evaluate.Sheet)
        )
    )
    return Cohort(sheet, split, family, n, tasks, repeats)
