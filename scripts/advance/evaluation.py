"""Score immutable forecasts on complete trial banks. No student is invoked here."""

from dataclasses import dataclass
from pathlib import Path

import numpy as np

from .contrasts import compare
from .data import CHARGE, Bank, Fold, Goals, locate, require, same
from .decisions import First, Pairs, Second, novelty
from .experiment import Timings
from .fit import Bundle, write
from .footprints import features, rule
from .forecast import Forecast, Hybrid, batch_ids, read, read_hybrid, schedule
from .network import edits
from .prices import Projection, Rows, dictionary
from .score import Population, Study, exercise, report


def cohorts(g):
    a, b = g.jobs(Fold.COMPARE)
    low = g.jobs(Fold.LOWERED)[0]
    matched = g.meta(low)[:, 9]
    same(matched, a[g.meta(a)[:, 4] == 3], "unmatched ordinary subset")
    same(g.meta(matched)[:, 2:8], g.meta(low)[:, 2:8], "lowered job metadata")
    u = g.jobs(Fold.UNIFORM)[1]
    left, right = u[::2], u[1::2]
    same(g.meta(left)[:, 4], np.full(12, 15), "uniform fifteen")
    same(g.meta(right)[:, 4], np.full(12, 16), "uniform sixteen")
    same(
        g.meta(left)[:, [2, 3, 5]],
        g.meta(right)[:, [2, 3, 5]],
        "unmatched ceiling controls",
    )
    return {1: (a, b), 2: (matched, b), 3: (low, b), 4: (a, left), 5: (a, right)}


@dataclass
class Saved:
    ids: np.ndarray
    book: Bundle
    forecast: Forecast
    hybrid: Hybrid
    failures: np.ndarray

    @classmethod
    def load(cls, g, deploy, published, development=False):
        deploy, published = Path(deploy), Path(published)
        ids = batch_ids(g, development)
        require(np.all(np.diff(ids) > 0), "forecast order")
        f = read(published / "ordinary", ids, deploy)
        h = read_hybrid(published / "hybrid", ids, deploy, g.bands(ids), f)
        models = schedule(deploy)
        return cls(
            ids, Bundle.load(deploy / "prices.npz"), f, h, models[models[:, 8] != 0, 0]
        )

    def subset(self, jobs):
        require(
            jobs.ndim == 1
            and len(jobs) > 0
            and jobs.dtype.kind in "iu"
            and np.all(jobs[1:] > jobs[:-1]),
            "expected ordered unique jobs",
        )
        i = locate(self.ids, jobs)

        def take(rows):
            return Rows(rows.n[i], rows.h[i])

        q, h = self.forecast, self.hybrid
        return Forecast(
            {k: v[i] for k, v in q.codes.items()},
            {k: take(v) for k, v in q.wide.items()},
        ), Hybrid(h.codes[i], take(h.wide), h.d[i], h.work[i])


def check_dictionary(book, g, fit):
    """Regenerate the fitting-only quantities to certify the supplied dictionary."""
    bands = g.bands(fit.b_ids)
    same(bands, book.bands, "fitting bands")
    same(fit.loss, book.loss, "fitting prices")
    same(edits(bands), book.sites, "edit sites")
    same(features(bands), book.features, "neighbor features")
    d = dictionary(fit.menu, fit.loss, rule(bands))
    for expected, record in (
        (d.eight.rows, book.rows),
        (d.seven.rows, book.seven),
        (d.rule, book.refitted),
    ):
        same(expected.n, record.n, "row denominators")
        same(expected.h, record.h, "row numerators")
    p = Projection(fit.menu, d.eight.rows)
    same(p.u, book.u, "price projection")
    same(p.c, book.c, "declaration projection")
    active = np.flatnonzero(p.active)
    fallback = active[p.scores(fit.loss)[:, active].sum(axis=0).argmax()]
    require(book.fallback == fallback, "fallback code")


def effort(fold, bank):
    """Count all actual bank trials, including each diagnostic on A."""
    for role, work in ((1, bank.at), (2, bank.bt)):
        s = bank.effort[bank.effort[:, 1] == role]
        yield (
            int(fold),
            role,
            len(np.unique(s[:, 0])),
            len(s),
            work.shape[0] * work.shape[1],
            *s[:, 3:].sum(axis=0),
        )


def prepare_population(g, saved, cohort, bank_a, bank_b, jobs):
    a, b = jobs
    q, h = saved.subset(b)
    pairs = Pairs(First(bank_a, a), Second(bank_b, b))
    pop = Population(g, Study(pairs, saved.book, q, h), cohort)
    exercise(g, bank_a, bank_b, pop, h)
    return pop


def scoring(base, deploy, published, output):
    output = Path(output)
    if output.exists():
        raise FileExistsError(output)
    t = Timings()
    g = Goals(base)
    saved = Saved.load(g, deploy, published)
    sets = cohorts(g)
    t.end(1, len(saved.ids))
    previous = Fold.EARLIER, Fold.FIT, Fold.TUNE
    banks = {k: Bank(base, g, k) for k in previous}
    check_dictionary(saved.book, g, banks[Fold.FIT])
    r = np.vstack([banks[k].menu.r for k in previous])
    h = np.vstack([banks[k].loss for k in previous]) @ CHARGE.T
    t.end(2, len(h))
    banks.update(
        (k, Bank(base, g, k)) for k in (Fold.COMPARE, Fold.LOWERED, Fold.UNIFORM)
    )
    t.end(3, len(saved.ids))
    output.mkdir()
    write(
        output / "effort.tsv",
        "fold role goals starts trials admitted representatives seconds classes partitions options",
        (row for k, bank in banks.items() for row in effort(k, bank)),
    )
    for c, jobs in sets.items():
        a = banks[Fold.LOWERED if c == 3 else Fold.COMPARE]
        b = banks[Fold.UNIFORM if c >= 4 else Fold.COMPARE]
        pop = prepare_population(g, saved, c, a, b, jobs)
        pairs = pop.study.pairs
        novel = novelty(pairs.first.menu.r, pairs.second.h, r, h)
        count = np.prod(pairs.shape)
        t.end(10 + c, count)
        report(pop, novel, output / str(c))
        compare(output / str(c), pop, saved.failures)
        t.end(20 + c, count)
        print(f"Checked population {c} with {count} ordered pairs", flush=True)
    t.save(output / "seconds.tsv")
