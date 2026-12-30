"""Numerical tables for independent recalculation from a release."""

import gzip
from io import TextIOWrapper

import numpy as np

from . import compare, diagnostics, economics, moments, sealed, statistics
from .diagnostics import Detail as D
from .registry import CROSSED, FEES, Arm, Model
from .scores import Metric as M


def _text(x):
    if isinstance(x, (int, np.integer)):
        return str(int(x))
    if not isinstance(x, (float, np.floating)):
        raise TypeError("expected a numerical field")
    if np.isinf(x):
        raise ValueError("unbounded result")
    return format(float(x), ".13g")


def table(stack, path, header):
    columns = header.split()
    if not columns or len(columns) != len(set(columns)):
        raise ValueError("unique field names required")
    raw = stack.enter_context(path.open("xb"))
    if path.suffix == ".gz":
        raw = stack.enter_context(
            gzip.GzipFile(filename="", mode="wb", compresslevel=6, fileobj=raw, mtime=0)
        )
    out = stack.enter_context(TextIOWrapper(raw, encoding="ascii", newline="\n"))
    out.write("\t".join(columns) + "\n")

    def write(*values):
        if len(values) != len(columns):
            raise ValueError(
                f"{path.name} expects {len(columns)} columns, got {len(values)}"
            )
        out.write("\t".join(map(_text, values)) + "\n")

    return write


def _fields(mean, name):
    return " ".join(
        (mean, *(name + "_" + p for p in ("low", "high", "wins", "ties", "losses")))
    )


def _paired(a, j):
    return (a.mean[j], a.low[j], a.high[j], a.wins[j], a.ties[j], a.losses[j])


def _average(q):
    valid = np.isfinite(q)
    if np.any(np.isinf(q)):
        raise ValueError("invalid result")
    n = valid.sum(0)
    return np.divide(
        np.nansum(q, axis=0), n, out=np.full(q.shape[1:], np.nan), where=n > 0
    )


def _max(x):
    return np.nanmax(x) if np.isfinite(x).any() else np.nan


def _counts(a):
    rows = a.reshape(-1, 6)
    return (*rows[:, :4].sum(0).astype(np.int64), *rows[:, 4:].mean(0))


_STAT = "active earlier first bits first_mass reply_mass"
_DATA = "family budget "
_DEPLOY = _DATA + "fee redraw method "
_BILL = "reference "
_PRICE = (
    _fields("fee_change", "both")
    + " "
    + _fields("adapt7", "new")
    + " "
    + _fields("adapt6_5", "old")
)


class Tables:
    def __init__(self, stack, root):
        def add(name, names, compact=False):
            return table(
                stack, root / (name + (".tsv.gz" if compact else ".tsv")), names
            )

        self.net = add(
            "net",
            _DEPLOY
            + "tasks repeats starts failures net log_sd start_sd ceiling share "
            + " ".join(
                _fields(*x)
                for x in [
                    ("gain", "direct"),
                    ("delta_productive", "productive"),
                    ("regret", "ceiling"),
                    ("vs_method", "primary"),
                ]
            ),
        )
        self.work = add(
            "work", _DEPLOY + "cases failed " + " ".join(x.name.lower() for x in M)
        )
        self.tasks = add(
            "tasks",
            _DEPLOY
            + "task cash den points_num points_den initial initial_den first erosion log_sd start_sd failed",
            True,
        )
        self.fits = add(
            "fits",
            _DATA
            + "method starts failed "
            + " ".join(x.name.lower() for x in D)
            + " worst_center worst_white worst_output_change worst_deficit invalid210 invalid84 outside13 outside14",
        )
        self.changes = add(
            "changes",
            _DEPLOY
            + _BILL
            + "cases "
            + _STAT
            + " "
            + _fields("delta", "contrast")
            + " first_loss_change reply_loss_change",
        )
        self.price = add("price", _DATA + "redraw method cases " + _STAT + " " + _PRICE)
        self.recovery = add(
            "recovery",
            _DEPLOY
            + _BILL
            + "rule initial delta first erosion now later never eroding q25 median q75",
        )
        self.horizons = add(
            "horizons", _DEPLOY + _BILL + "horizon " + _fields("net", "cumulative")
        )
        self.acquisition = add(
            "acquisition",
            _DATA
            + "rule logs campaigns half strokes points declarations passes removed "
            "half_vs_productive half_vs_full points_vs_productive points_vs_full strokes_vs_productive strokes_vs_full",
        )
        self.triggers = add(
            "triggers",
            _DATA
            + "rule majority triple eligible purchases low two three zero_logs zero_tasks absent_logs absent_tasks "
            "zero_when_eligible_logs zero_when_eligible_tasks",
        )
        self.products = add(
            "products",
            _DATA
            + "method term power0 power1 power2 power3 logs eligible sum absent zero primitive target estimate bias mae rmse negative",
        )
        self.spectra = add(
            "spectra",
            _DATA
            + "task repeat source bank rows columns rank near2 near7 near9 "
            + " ".join(f"s{i + 1}" for i in range(20)),
            True,
        )
        self.blocks = add("blocks", _DATA + "task unique13 unique14 cases native")

    def acquired(self, c):
        head = c.family, c.n
        s = c.sheet
        b = c.tasks * c.repeats
        total = s.totals.sum(0)
        for k, r in enumerate(total):
            self.acquisition(
                *head,
                k,
                b,
                b * c.n,
                *r,
                *(r[i] - total[ref, i] for i in (0, 2, 1) for ref in (2, 1)),
            )
            for side in range(2):
                count = s.triples[:, k, side]
                for code in range(28):
                    if code == 0:
                        row = count.sum(1)
                        digits = 0
                    else:
                        row = count[:, code - 1]
                        i = code - 1
                        digits = 111 + 100 * (i // 9) + 10 * ((i % 9) // 3) + i % 3
                    high = row[:, 1:]
                    eligible = row.sum(1)
                    bought = high.sum(1)
                    at = eligible.reshape(c.tasks, c.repeats).sum(1)
                    purchases = bought.reshape(c.tasks, c.repeats).sum(1)
                    self.triggers(
                        *head,
                        k,
                        2 + side,
                        digits,
                        eligible.sum(),
                        bought.sum(),
                        *high.sum(0),
                        (bought == 0).sum(),
                        (purchases == 0).sum(),
                        (eligible == 0).sum(),
                        (at == 0).sum(),
                        ((eligible > 0) & (bought == 0)).sum(),
                        ((at > 0) & (purchases == 0)).sum(),
                    )
        for i, m in enumerate(diagnostics.PRODUCTS):
            for j, t in enumerate(moments.TERMS):
                den, raw, x, y, primitive = s.events[:, i, j].T
                error = x - y
                zero = (
                    np.nan
                    if m.arm == Arm.SIGNED
                    else np.count_nonzero((raw == 0) & (den > 0))
                )
                negative = (
                    np.nan if m.arm == Arm.SIGNED else np.count_nonzero(x < -1.0e-10)
                )
                self.products(
                    *head,
                    m.method().key,
                    j,
                    *(t.count(k) for k in range(4)),
                    b,
                    int(den.sum()),
                    raw.sum(),
                    (den == 0).sum(),
                    zero,
                    primitive.mean(),
                    y.mean(),
                    x.mean(),
                    error.mean(),
                    np.abs(error).mean(),
                    np.sqrt(np.mean(error**2)),
                    negative,
                )
        for i, k, j in np.ndindex(s.spectra.shape[:3]):
            t, r = divmod(i, c.repeats)
            row = s.spectra[i, k, j]
            values = row[2:]
            defined = row[0] > 0
            rank = int(np.count_nonzero(values > 1.0e-10)) if defined else -1
            near = [
                int(values[h - 1] - values[h] < 1.0e-8) if defined else -1
                for h in (2, 7, 9)
            ]
            self.spectra(
                *head,
                t,
                r,
                (1, CROSSED)[k],
                j,
                int(row[0]),
                int(row[1]),
                rank,
                *near,
                *values,
            )
        for x in c.methods:
            ids = sealed.where(c.n, x)
            rows = s.detail[:, ids].reshape(-1, len(D))
            total_fits = len(rows)
            failed = (~s.valid[:, ids]).sum()
            worst = (
                _max(rows[:, j])
                for j in (D.CENTER, D.WHITE, D.OUTPUT_CHANGE, D.MAX_DEFICIT)
            )
            invalid = (
                np.sum(rows[:, j] > 0) if np.isfinite(rows[:, j]).any() else np.nan
                for j in (D.NEGATIVE210, D.NEGATIVE84, D.OUT13, D.OUT14)
            )
            self.fits(
                *head, x.key, total_fits, failed, *_average(rows), *worst, *invalid
            )
        for t, pair in enumerate(s.unique):
            cases = len(sealed.axis(c.n)) * c.repeats * len(FEES)
            self.blocks(*head, t, *pair, cases, pair.sum() * 2401)

    def prices(self, c, draw):
        a = compare.adaptation(c, draw)
        for j, m in enumerate(c.methods):
            use = c.sheet.reprice[:, draw][:, sealed.where(c.n, m)]
            self.price(
                c.family,
                c.n,
                draw,
                m.key,
                use.size // 6,
                *_counts(use),
                *_paired(a.bill, j),
                *_paired(a.at_new, j),
                *_paired(a.at_old, j),
            )

    def _billing(self, c, head, methods, ref, bill):
        result = bill.summary(c.samples)
        for k, (i, j) in enumerate(zip(methods, ref, strict=True)):
            m = c.methods[i]
            key = (*head, m.key, c.methods[j].key)
            self.recovery(
                *key,
                int(statistics.acquisition(m.model)),
                result[0].mean[k],
                sum(bill.gain[:, k]) / (bill.den * c.tasks),
                bill.first[k],
                bill.expire[k],
                bill.now[k],
                bill.later[k],
                bill.never[k],
                bill.eroding[k],
                *bill.percentiles[k],
            )
            for t, group in zip((0, *economics.HORIZONS), result, strict=True):
                self.horizons(*key, t, *_paired(group, k))

    def condition(self, c, a):
        if (a.split, a.family, a.n) != (c.split, c.family, c.n):
            raise ValueError("use a complete matched assessment")
        head = (c.family, c.n, a.fee, a.draw)
        ip = FEES.index(a.fee)
        s = c.sheet
        p = a.panel
        points = compare.point_counts(c, a.draw)
        data = s.value[:, ip, a.draw]
        means = []
        for i, m in enumerate(c.methods):
            key = (*head, m.key)
            self.net(
                *key,
                c.tasks,
                c.repeats,
                m.model.starts,
                p.failures[:, i].sum(),
                a.mean[i],
                np.sqrt(p.log_var[:, i].mean()),
                np.sqrt(p.start_var[:, i].mean()),
                c.methods[p.opportunity].key,
                a.share[i],
                *_paired(a.direct, i),
                *_paired(a.productive, i),
                *_paired(a.regret, i),
                *_paired(a.primary, i),
            )
            rows = data[:, sealed.where(c.n, m)].reshape(-1, len(M))
            mean = _average(rows)
            means.append(mean)
            if abs(mean[M.NET] - a.mean[i]) > 1.0e-11:
                raise ArithmeticError("physical and task means disagree")
            self.work(*key, len(rows), p.failures[:, i].sum(), *mean)
            for t in range(c.tasks):
                self.tasks(
                    *key,
                    t,
                    p.cash[t, i],
                    p.den,
                    points[t, ip, i],
                    p.den // 2,
                    p.initial[t, i],
                    p.initial_den,
                    a.bill.times[t, i],
                    a.bill.erosion[t, i],
                    np.sqrt(p.log_var[t, i]),
                    np.sqrt(p.start_var[t, i]),
                    p.failures[t, i],
                )
        pairs = a.variants
        for k, (i, j) in enumerate(zip(pairs.methods, pairs.ref, strict=True)):
            use = s.change[:, ip, a.draw][:, sealed.where(c.n, c.methods[i])]
            self.changes(
                *head,
                c.methods[i].key,
                c.methods[j].key,
                use.size // 6,
                *_counts(use),
                *_paired(pairs.paired, k),
                *(means[i][h] - means[j][h] for h in (M.FIRST, M.REPLY)),
            )
        all_methods = range(len(c.methods))
        productive = c.methods.index(Model(Arm.PRODUCTIVE).method())
        self._billing(c, head, all_methods, [productive] * len(c.methods), a.bill)
        learning = a.training
        self._billing(c, head, learning.methods, learning.ref, learning.bill)
