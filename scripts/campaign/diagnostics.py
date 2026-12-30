"""What fitted the paid work, what predicted fresh work and what was repaired."""

from dataclasses import dataclass
from enum import IntEnum

import numpy as np

from . import (
    account,
    banks,
    decoder,
    issue,
    moments,
    plans,
    population,
    probability,
    registry,
    release,
    sealed,
    spectrum,
)
from .registry import CROSSED, FEES, STRENGTH, Arm, Model
from .scores import Metric as M

PRODUCTS = (Model(Arm.SIGNED),) + tuple(Model(Arm.HIGH, s) for s in (1, 3, 4, 5))


class Detail(IntEnum):
    # Costs on the acquired smoothed bank.
    TRAINING_ERROR = 0
    TAIL = 1
    GAP = 2
    OBJECTIVE = 3
    CENTER = 4
    WHITE = 5
    OUTPUT_CHANGE = 6
    BYTES = 7
    ACTIVE = 8
    # Probability repair diagnostics.
    NEGATIVE = 9
    NEGATIVE_MASS = 10
    MISSING = 11
    BLOCK_ERROR = 12
    MARGINAL_TV = 13
    NON_PSD = 14
    MAX_DEFICIT = 15
    PROJECTED = 16
    # Counts for signed or high product estimators.
    ABSENT = 17
    NEGATIVE210 = 18
    NEGATIVE84 = 19
    OUT13 = 20
    OUT14 = 21


def alignment(raw, bank, sigma, width):
    """Split raw table error by the best attainable width on this bank."""
    p = bank / bank.sum((1, 2), keepdims=True)
    r = p.sum(2, keepdims=True)
    c = p.sum(1, keepdims=True)
    error = (r * (raw - p / r) ** 2 / c).sum((1, 2))
    tail = (sigma[:, width:] ** 2).sum(1)
    gap = error - tail
    if np.any(gap < -1.0e-10):
        raise ArithmeticError("forecast below the attainable error")
    return error, tail, gap


def violations(row, signed):
    likelihood = moments.likelihoods(row.out, signed)
    wrong = likelihood < -1.0e-10
    result = [(row.stats == 0).sum(1), wrong.sum(1), wrong[:, :84].sum(1)]
    for fee in FEES:
        g = moments.gains(row.out, fee, signed)
        m = likelihood[:, :84, None]
        outside = (g < -fee / 2 * m - 1.0e-10) | (g > (12 - fee / 2) * m + 1.0e-10)
        result.append(outside.sum((1, 2)))
    return np.column_stack(result)


def _primitive(source, laws, truth):
    """For a low-ending trigger the observable is a different product."""
    if source not in (4, 5):
        return truth
    out = truth.copy()
    for j, t in enumerate(moments.TERMS):
        if len(t) != 4:
            continue
        a = sum(v < 2 for v in t)
        if a not in (1, 3):
            continue
        major = int(a == 1)
        k = t.count(2 * major + 1)
        if k == 1 or (k == 2 and source == 5):
            continue
        threes = {0: 0, 2: 1, 3: 2}[k]
        w = laws[:, :, major] / 100
        grade = t.count(2 * (1 - major) + 1)
        extra = laws[:, :, 1 - major, 1 + grade] / 100
        out[:, j] = (
            w[:, :, 1] ** (2 - threes) * w[:, :, 2] ** threes * w[:, :, 0] * extra
        ).mean(1)
    return out


def _events(saved, laws):
    """The denominator and observed sum refer to the primitive, before subtraction."""
    x = laws[:, :, :, 1:].reshape(-1, 8, 4) / 100
    y = x.reshape(-1, 8, 2, 2)
    signed = np.stack((y.sum(-1) - 6.5 / 12, y[..., 0] - y[..., 1]), axis=-1).reshape(
        x.shape
    )

    def target(q):
        return np.column_stack([q[:, :, t].prod(-1).mean(1) for t in moments.TERMS])

    direct = target(x)
    rows = []
    for m in PRODUCTS:
        row = saved.fits[m]
        truth = target(signed) if m.arm == Arm.SIGNED else direct
        rows.append(
            np.stack(
                [
                    row.stats,
                    row.theta,
                    row.out,
                    truth,
                    _primitive(m.source, laws, truth),
                ],
                axis=-1,
            )
        )
    return np.stack(rows, axis=1)


@dataclass(frozen=True)
class _Sample:
    bank: np.ndarray
    s: np.ndarray
    spectra: np.ndarray


def _sample(saved, laws, source):
    n = saved.paid.job.n
    m = np.stack([account.scale(law, source == CROSSED) for law in laws])
    avg = banks.expected(m / m[:, :1])
    population = avg.pair
    expected = banks.smooth(banks.Bank(avg.one * n, population * n), STRENGTH).pair
    one, pair, s = saved.spectra[source]
    fitted = banks.smooth(banks.Bank(one, pair), STRENGTH).pair
    items = []
    for data in (population, expected, pair, fitted):
        t = spectrum.observed(data)
        items.append(np.column_stack([t.rows, t.cols, t.s]))
    if not np.allclose(items[3][:, 2:], s, atol=1.0e-12, rtol=0.0):
        raise ValueError("stored spectrum disagrees with acquired bank")
    items[3][:, 2:] = s
    return _Sample(fitted, s, np.stack(items, axis=1))


def _width(m):
    if Arm.INTERCEPT <= m.arm <= Arm.SVD9:
        return (0, 2, 7, 9)[m.arm - Arm.INTERCEPT]
    if m.arm >= 30 and m.arch.aligned:
        return m.arch.width
    if m.arm == Arm.PAIR:
        return 20
    # Backoff and softmax have no equivalent rank constraint on cells.
    return None


def _pair_detail(m, row, est, sample):
    raw = np.where(row.valid[:, None, None], row.out, 1 / 21)
    d = est.decoded
    cov = decoder.variance_gap(d.joint)
    repair = np.column_stack(
        [
            d.negative.sum((1, 2)),
            np.maximum(-raw, 0).sum((1, 2)),
            d.missing.sum((1, 2, 3)),
            d.block_error.mean((1, 2, 3)),
            d.drift.sum(-1).mean((1, 2)) / 2,
            (cov > 1.0e-10).sum(1),
            cov.max(1),
        ]
    )
    width = _width(m)
    bank = sample.bank.repeat(m.starts, 0)
    s = sample.s.repeat(m.starts, 0)
    result = np.full((len(raw), 3), np.nan)
    ok = row.valid
    amounts = alignment(raw[ok], bank[ok], s[ok], 20 if width is None else width)
    if width is None:
        result[ok, 0] = amounts[0]
    else:
        result[ok] = np.column_stack(amounts)
        if m.arm >= 30:
            excess = row.stats[ok, 3] - (width - (s[ok, :width] ** 2).sum(1))
            if np.any(abs(excess - amounts[2]) > 1.0e-9):
                raise ArithmeticError("alignment identity lost after reload")
        elif np.any(abs(amounts[2]) > 1.0e-10):
            raise ArithmeticError("inexact decomposition control")
    return result, repair


@dataclass(frozen=True)
class Measured:
    detail: np.ndarray
    spectra: np.ndarray
    events: np.ndarray
    valid: np.ndarray
    pair: np.ndarray
    one: np.ndarray
    raw: np.ndarray
    signed: np.ndarray
    base: np.ndarray
    products: np.ndarray
    direct: np.ndarray
    mass: np.ndarray

    def errors(self, values, rows, forced):
        """Fill the forecast columns on one task, with all replicates and starts."""
        use = self.valid[rows]
        if not use.size or not np.any(np.all(self.mass[rows] == forced.m, axis=(0, 2))):
            raise ValueError("the paid logs and the scoring task must agree")
        if values.shape != (*use.shape, len(M)):
            raise ValueError("one matching row per issued action")
        result = values.reshape(-1, len(M))
        result[:, M.IMMEDIATE_ERROR :] = np.nan
        for array in (self.pair, self.raw, self.signed, self.products):
            q = array[rows].reshape(len(result), *array.shape[2:])
            where = use.flatten() & np.isfinite(q.reshape(len(result), -1)[:, 0])
            if not where.any():
                continue
            x = q[where]
            if array is self.raw:
                result[where, M.CELL_ERROR] = forced.cell_error(x)
            elif array is self.products:
                mode = self.direct[rows].flatten()
                for signed in (False, True):
                    mask = where & (mode == signed)
                    if mask.any():
                        error = forced.products(q[mask], signed)
                        result[mask, M.PRODUCT_IMMEDIATE : M.CELL_ERROR] = (
                            np.column_stack(error)
                        )
            else:
                if array is self.pair:
                    one = self.one[rows].reshape(-1, 84, 2, 3)[where]
                    error = forced.error(plans.quote(x, forced.fee), pair=x, one=one)
                else:
                    base = self.base[rows].reshape(-1, 84, 2, 3)[where]
                    t = decoder.reprice(x, base, forced.fee)
                    error = forced.error(t.terms, receipt=t.receipt)
                result[where, M.IMMEDIATE_ERROR : M.PRODUCT_IMMEDIATE] = (
                    np.column_stack(error)
                )
        values[:] = result.reshape(values.shape)


def measure(saved, laws):
    """Expand retained forecasts once per distinct numerical address."""
    n = saved.paid.job.n
    b, c = saved.valid.shape
    if laws.shape != (b, 8, 2, 3) or c != len(sealed.axis(n)):
        raise ValueError("use one task law per log")

    ids = saved.paid.job.ids
    expected = np.stack([population.task(*idx[:3]) for idx in ids.tolist()])
    if not np.array_equal(laws, expected):
        raise ValueError("a task law disagrees with its address")
    mass = np.stack([[account.scale(law, d) for d in (False, True)] for law in laws])

    def empty(*shape):
        return np.full((b, c, *shape), np.nan)

    samples = {s: _sample(saved, laws, s) for s in saved.sources}
    data = Measured(
        empty(len(Detail)),
        np.stack([s.spectra for s in samples.values()], axis=1),
        _events(saved, laws),
        saved.valid,
        empty(28, 2, 2, 3, 3),
        empty(84, 2, 3),
        empty(28, 21),
        empty(28, 9),
        empty(84, 2, 3),
        empty(70),
        np.zeros((b, c), bool),
        mass / mass[:, :, :1],
    )
    prior = issue.single(probability.one(banks.PRIOR[None]))
    data.pair[:, 3] = prior.joint[0]
    data.one[:, 3] = prior.own[0]
    for m, row in saved.fits.items():
        d = np.full((len(row.valid), len(Detail)), np.nan)

        def block(x, starts=m.starts):
            return x.reshape(b, starts, *x.shape[1:])

        if m in PRODUCTS:
            cols = sealed.where(n, m.method())
            data.products[:, cols] = block(row.out)
            data.direct[:, cols] = m.arm == Arm.SIGNED
            d[:, Detail.ABSENT :] = violations(row, m.arm == Arm.SIGNED)
            data.detail[:, cols] = block(d)
            continue
        est, common = release.estimate(saved, m, row)
        if est.decoded is not None:
            error, repair = _pair_detail(m, row, est, samples[m.source])
            d[:, : Detail.OBJECTIVE] = error
            d[:, Detail.NEGATIVE : Detail.PROJECTED] = repair
        if est.signed is not None:
            t = decoder.reprice(est.signed, common, 14)
            d[:, Detail.PROJECTED] = t.repaired.sum((1, 2))
        if m.arm >= 30:
            d[:, Detail.OBJECTIVE] = row.stats[:, 3]
            if m.arch.aligned:
                d[:, Detail.CENTER] = row.stats[:, 4:6].max(1)
                d[:, Detail.WHITE] = row.stats[:, 6:8].max(1)
            d[:, Detail.OUTPUT_CHANGE] = row.stats[:, 8]
        elif Arm.MIX1 <= m.arm <= Arm.GRID:
            d[:, Detail.OBJECTIVE] = np.split(row.stats, 2, axis=1)[1].max(1)
        for k, r in enumerate(registry.versions(m, n)):
            cols = sealed.where(n, r)
            if est.signed is not None:
                data.signed[:, cols] = block(est.signed)
                data.base[:, cols] = block(common)
            else:
                data.pair[:, cols] = block(est.pairs(r.view))
                data.one[:, cols] = block(est.own)
                if est.decoded is not None:
                    data.raw[:, cols] = block(row.out)
            packet = saved.packets[m]
            d[:, Detail.BYTES] = packet.changed[:, :, k].sum(1)
            d[:, Detail.ACTIVE] = packet.active[:, :, k].sum(1)
            data.detail[:, cols] = block(d)
    data.detail[~saved.valid] = np.nan
    return data
