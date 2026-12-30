"""Evaluate a new replay, after confirming all of its issued action bits."""

from __future__ import annotations

import argparse
from collections.abc import Iterator, Sequence
from contextlib import ExitStack
from dataclasses import astuple, dataclass, fields
from fractions import Fraction
from itertools import product
from pathlib import Path
from statistics import median

from . import chord, clock, compare, learning, ledger, outcomes, policy

PUBLISHED = Path(__file__).resolve().parents[2] / "docs/results/drift/choices.tsv"
MAIN = (0, 3, 1)
METHODS = range(policy.COUNT)


@dataclass(frozen=True, slots=True)
class Key:
    setting: int
    c: int
    quarters: int
    upper: bool
    window: int
    omit: int
    equal: bool


def keys(e: outcomes.Evaluation) -> Iterator[Key]:
    groups = (*clock.DEVELOP, 1, *clock.TEST, 0)
    for j, c, p in product(range(len(clock.SETTINGS)), learning.FEES, policy.PRICES):
        base = (j, c, int(4 * p))
        drops = e.runs if base == MAIN else (e.longest,)
        windows = [(w, 0) for w in groups] + [(0, r) for r in drops]
        for upper, (window, omit), equal in product(
            (False, True), windows, (False, True)
        ):
            yield Key(*base, upper, window, omit, equal)


def required(key: Key, longest: int) -> tuple[int, ...]:
    if (key.c, key.quarters) != (3, 1) or key.upper or key.setting > 6:
        return ()
    if (key.window, key.omit) not in ((202407, 0), (202408, 0), (0, longest)):
        return ()
    return (*policy.FREE, 12, *((18, 20) if key.setting == 0 else ()))


@dataclass(frozen=True, slots=True)
class Check:
    number: int
    key: Key
    rival: int
    n: int
    margin: ledger.Amount

    @property
    def passed(self) -> bool:
        return self.n > 0 and self.margin is not None and self.margin > 0


def verdict(rows: Sequence[Check], longest: int) -> bool:
    # Each comparison has a unique physical population and weighting.
    expected = {
        (Key(s, 3, 1, False, w, d, e), k)
        for s, (w, d), e in product(
            range(7), ((0, longest), (202407, 0), (202408, 0)), (False, True)
        )
        for k in (*policy.FREE, 12, 18, 20)
        if not s or k not in (18, 20)
    }
    if len(rows) != 558 or {(r.key, r.rival) for r in rows} != expected:
        raise ValueError("the required comparisons are incomplete or duplicated")
    return all(r.passed for r in rows)


@dataclass(frozen=True, slots=True)
class Panel:
    number: int
    key: Key
    ledger: ledger.Ledger
    comparison: compare.Comparison


def panels(e: outcomes.Evaluation) -> Iterator[Panel]:
    for j, key in enumerate(keys(e), 1):
        block = e.grid[key.setting, key.c, key.quarters]
        selection = outcomes.select(block, key.upper, key.window, omit=key.omit)
        q = ledger.compute(selection, key.equal)
        yield Panel(j, key, q, compare.analyze(q))


def checks(row: Panel, longest: int) -> Iterator[Check]:
    for k in required(row.key, longest):
        yield Check(row.number, row.key, k, row.ledger.n, row.comparison.versus[k].mean)


def panel_row(row: Panel) -> tuple:
    q = row.ledger
    a = row.comparison
    return (
        row.number,
        *astuple(row.key),
        q.scheduled,
        q.n,
        q.runs,
        q.eligible,
        q.defined,
        q.oracle,
        policy.bits(q.free),
        policy.bits(q.plain),
        policy.bits(q.constants),
        a.work,
        a.purchases,
        a.actions,
        a.known,
        a.rate,
        a.best_free,
        a.additional,
        a.neither,
        a.benefit,
        a.paid,
        a.avoided,
        a.forgone,
        a.best_selector,
        a.best_perfect,
        a.best_valid,
        a.value_selector,
        a.value_perfect,
        a.value_valid,
    )


def run_totals(e: outcomes.Evaluation):
    trials = e.grid[MAIN]
    for run, upper in product(e.runs, (False, True)):
        rows = outcomes.select(trials, upper, 0, only=run)
        month = rows[0].trial.pair.visit.month
        q = ledger.compute(rows, False)
        summary = compare.analyze(q)

        def total(x, n=q.n):
            return x * n if n else None

        for k, r in enumerate(q.methods):
            d = summary.versus[k]
            yield (
                month,
                run,
                upper,
                k,
                q.scheduled,
                q.n,
                q.defined,
                q.eligible,
                r.attempts,
                r.failed,
                r.checks,
                r.purchases,
                r.verified,
                r.missed,
                r.avoidable,
                total(r.gross),
                total(r.spend),
                total(r.mean),
                total(r.every_fee),
                d.to_verify,
                d.to_carry,
                d.helpful,
                d.hurtful,
                d.neutral,
                d.gain,
                d.harm,
                d.tie,
                total(d.by_verify),
                total(d.by_carry),
                total(d.mean),
            )


def _readings(book, month, upper):
    return [
        p.upper if upper else p.lower for p in book.values() if p.visit.month == month
    ]


def tracking(book: dict[int, outcomes.Pair]):
    for month, upper in product(clock.DEVELOP + clock.TEST, (False, True)):
        rows = _readings(book, month, upper)
        for k, codes in enumerate(([r.anchor for r in rows], [r.target for r in rows])):
            yield month, upper, k, *(codes.count(code) for code in chord.Status)


def _range(values):
    return (
        len(values),
        min(values, default=None),
        median(values) if values else None,
        max(values, default=None),
    )


def scales(book: dict[int, outcomes.Pair]):
    for month, upper in product(clock.DEVELOP + clock.TEST, (False, True)):
        rows = _readings(book, month, upper)
        values = [r.scale for r in rows if r.scale is not None]
        yield month, upper, sum(r.y is not None for r in rows), *_range(values)


def lag(book: dict[int, outcomes.Pair]):
    for month, visit, endpoint in product(clock.DEVELOP + clock.TEST, (0, 1), (0, 1)):
        times = [
            r.lags[2 * visit + endpoint]
            for r in book.values()
            if r.visit.month == month
        ]
        yield (
            month,
            visit,
            endpoint,
            *_range([t / clock.SEC for t in times if t is not None]),
        )


def sign(v):
    return None if v is None else int(v > 0) - int(v < 0)


def _field(v):
    if v is None:
        return "-"
    if isinstance(v, (float, Fraction)):
        return format(float(v), ".12g")
    return str(int(v))


def _table(stack: ExitStack, path: Path, header: str):
    columns = header.split()
    f = stack.enter_context(path.open("w", encoding="ascii", newline=""))
    f.write("\t".join(columns) + "\n")

    def emit(values: tuple):
        if len(values) != len(columns):
            raise ValueError("wrong number of table fields")
        f.write("\t".join(map(_field, values)) + "\n")

    return emit


PANEL = "panel setting c quarters upper window omit equal scheduled n runs eligible defined oracle free plain constants effective_runs purchase_runs change_runs known rate best_free additional neither benefit paid avoided forgone best_selector best_perfect best_valid value_selector value_perfect value_valid"
METHOD = "panel method " + " ".join(f.name for f in fields(ledger.Method))
VERSUS = "panel rival sign " + " ".join(f.name for f in fields(compare.Margin))
CHECK = "panel setting window omit equal rival n margin pass"
RUN = "month run upper method scheduled n defined eligible attempts failed checks purchases verified missed avoidable gross spend cost every_fee to_verify to_carry helpful hurtful neutral gain harm tie by_verify by_carry margin"
TRACK = "month upper visit value withheld time layout coordinate registration"
LAG = "month visit endpoint n min_s median_s max_s"
SCALE = "month upper defined n min_ppm median_ppm max_ppm"


def report(e: outcomes.Evaluation, destination: Path) -> bool:
    destination.mkdir(parents=True, exist_ok=True)
    tested = []
    with ExitStack() as stack:
        write_summary = _table(stack, destination / "panels.tsv", PANEL)
        write_policy = _table(stack, destination / "methods.tsv", METHOD)
        write_pair = _table(stack, destination / "versus.tsv", VERSUS)
        for row in panels(e):
            write_summary(panel_row(row))
            for k in METHODS:
                write_policy((row.number, k, *astuple(row.ledger.methods[k])))
                if k != policy.PRIMARY:
                    m = row.comparison.versus[k]
                    write_pair((row.number, k, sign(m.mean), *astuple(m)))
            tested.extend(checks(row, e.longest))
        answer = verdict(tested, e.longest)
        write_check = _table(stack, destination / "checks.tsv", CHECK)
        for check in tested:
            key = check.key
            write_check(
                (
                    check.number,
                    key.setting,
                    key.window,
                    key.omit,
                    key.equal,
                    check.rival,
                    check.n,
                    check.margin,
                    check.passed,
                )
            )
        for filename, columns, data in (
            ("runs", RUN, run_totals(e)),
            ("tracker", TRACK, tracking(e.book)),
            ("lag", LAG, lag(e.book)),
            ("scale", SCALE, scales(e.book)),
        ):
            save = _table(stack, destination / (filename + ".tsv"), columns)
            for record in data:
                save(record)
    return answer


def run(destination: Path) -> bool:
    return report(outcomes.evaluate(PUBLISHED), destination)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("destination", type=Path)
    args = parser.parse_args()
    print(
        "All strict comparisons passed"
        if run(args.destination)
        else "Strict benefit was not established"
    )


if __name__ == "__main__":
    main()
