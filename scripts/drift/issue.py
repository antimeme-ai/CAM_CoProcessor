"""Issue choices before seeing the second tracker result on later jobs."""

from __future__ import annotations

import argparse
from collections.abc import Iterable, Iterator
from dataclasses import dataclass
from itertools import chain, groupby
from pathlib import Path
from statistics import median

import numpy as np

from . import chord, clock, inputs, learning, policy, source

CHOICES = "setting month run pair c quarters first_offered forced eligible success paid verify can_carry can_verify uncertain donor_run alternate"
CALENDAR = "setting month visits runs pairs tails announced future pending stale offered first_offered second_offered delivered repeated out_of_sequence possible eligible success"
QUALITY = "setting month reader value withheld time layout coordinate registration max_rms worst_rank min_margin unstable"
AGES = "setting month field n min_s median_s max_s"
FIT = "setting c scheduled usable runs eligible eligible_runs matched matched_runs november_matched changes positive zero negative change_runs max_run_changes november_matched_runs slope_defined november_slope_defined"


@dataclass(frozen=True, slots=True)
class Exposure:
    session: inputs.Session
    receipt: inputs.Purchase
    target: chord.Reading = chord.WITHHELD


@dataclass(frozen=True, slots=True)
class Flow:
    setting: int
    notices: tuple[inputs.Notice, ...]
    exposures: tuple[Exposure, ...]
    rows: tuple[policy.Result, ...]


@dataclass(frozen=True, slots=True)
class School:
    model: learning.Fit
    examples: tuple[inputs.Example, ...]
    flow: Flow


def learn(data: source.Archive, setting: int) -> School:
    if data.scope != source.Scope.EARLIER:
        raise PermissionError("require the fitting archive")
    log, inputs_used, jobs = [], [], []
    for s in inputs.sessions(data, clock.SETTINGS[setting], clock.FIT, log):
        record = inputs.lesson(data, s)
        inputs_used.append(Exposure(s, record.receipt, record.target))
        jobs.append(record.example)
    flow = Flow(setting, tuple(log), tuple(inputs_used), ())
    return School(learning.fit(jobs), tuple(jobs), flow)


def predict(data: source.Archive, setting: int, model: learning.Fit) -> Flow:
    if data.scope == source.Scope.EARLIER:
        months = clock.DEVELOP
    elif data.scope == source.Scope.ISSUE:
        months = clock.TEST
    else:
        raise PermissionError("require the development or issue archive")
    log, observed, orders = [], [], []
    for s in inputs.sessions(data, clock.SETTINGS[setting], months, log):
        result = policy.act(data, s, model)
        observed.append(Exposure(s, result[0].indication))
        orders.extend(result)
    return Flow(
        setting,
        tuple(log),
        tuple(observed),
        tuple(policy.rotate(orders, model.measures)),
    )


def _bits(flags: Iterable[bool]) -> int:
    return policy.bits(j for j, value in enumerate(flags) if value)


def decisions(flow: Flow) -> Iterator[tuple[int, ...]]:
    for r in flow.rows:
        s = r.session
        v = s.trigger.visit
        # The mismatch action must already include a valid donor, if required.
        r.choose(20)
        yield (
            flow.setting,
            v.month,
            v.run,
            v.pair,
            r.c,
            int(4 * r.p),
            int(s.access.before.offered),
            int(s.history.forced),
            int(s.history.eligible),
            int(r.indication.value is not None),
            r.paid,
            _bits(a.verify for a in r.choices),
            _bits(a.carry for a in r.choices),
            _bits(a.check for a in r.choices),
            _bits(a.uncertain for a in r.choices),
            r.donor_run,
            -1 if r.alternate is None else int(r.alternate.verify),
        )


def calendar(flow: Flow):
    for month, block in groupby(flow.notices, key=lambda n: n.event.visit.month):
        items = list(block)
        lines = [a.offer for a in items]
        visits = [a.event.visit for a in items]
        pairs = [a for a in flow.exposures if a.session.trigger.visit.month == month]
        timing = [z.session.access for z in pairs]
        yield (
            flow.setting,
            month,
            len(lines),
            len({v.run for v in visits}),
            len(pairs),
            sum(not v.pair for v in visits),
            sum(bool(g.scan) for g in lines),
            sum(g.future for g in lines),
            sum(bool(g.scan) and g.ages is None for g in lines),
            sum(g.ages is not None and not g.offered for g in lines),
            sum(g.offered for g in lines),
            sum(g.before.offered for g in timing),
            sum(g.after.offered for g in timing),
            sum(g.delivered for g in timing),
            sum(
                g.before.offered and g.after.offered and not g.distinct for g in timing
            ),
            sum(
                g.delivered
                and g.before.offered
                and g.after.offered
                and g.distinct
                and not g.sequenced
                for g in timing
            ),
            sum(g.possible for g in timing),
            sum(x.session.history.eligible for x in pairs),
            sum(x.receipt.value is not None for x in pairs),
        )


def ages(flow: Flow):
    for month, block in groupby(flow.notices, key=lambda n: n.event.visit.month):
        samples = [
            (*n.offer.ages, n.offer.duration) for n in block if n.offer.ages is not None
        ]
        for j in range(4):
            times = [s[j] / clock.SEC for s in samples]
            yield (
                flow.setting,
                month,
                j,
                len(times),
                min(times, default=None),
                median(times) if times else None,
                max(times, default=None),
            )


def quality(flow: Flow):
    for month, block in groupby(
        flow.exposures, key=lambda n: n.session.trigger.visit.month
    ):
        jobs = list(block)
        for k, r in enumerate(
            (
                [a.session.old for a in jobs],
                [a.session.first for a in jobs],
                [a.receipt.result for a in jobs],
                [a.target for a in jobs],
            )
        ):
            if k == 3 and month not in clock.FIT:
                continue
            yield (
                flow.setting,
                month,
                k,
                *(sum(v.code == c for v in r) for c in chord.Status),
                max((v.rms for v in r if v.rms is not None), default=None),
                max((v.rank for v in r if v.rank is not None), default=None),
                min((v.margin for v in r if v.margin is not None), default=None),
                sum(v.stable is False for v in r),
            )


def fitting(school: School):
    valid = [r for r in school.examples if r.y is not None]
    eligible = [r for r in valid if r.history.eligible]
    matched = [r for r in eligible if r.x is not None]
    folds = school.model.folds
    model = school.model.measures
    for j, c in enumerate(learning.FEES):
        changes = [r.run for r in folds if r.disagreements[j]]
        gain = [f.gain[j] for f in folds]
        yield (
            school.flow.setting,
            c,
            len(school.examples),
            len(valid),
            len({r.run for r in valid}),
            len(eligible),
            len({r.run for r in eligible}),
            len(matched),
            len({r.run for r in matched}),
            sum(r.month == 202311 for r in matched),
            len(changes),
            sum(x > 0 for x in gain),
            sum(x == 0 for x in gain),
            sum(x < 0 for x in gain),
            len(set(changes)),
            max((changes.count(r) for r in set(changes)), default=0),
            len({r.run for r in matched if r.month == 202311}),
            int(model.slope is not None),
            int(model.november is not None),
        )


@dataclass(frozen=True, slots=True)
class Campaign:
    schools: tuple[School, ...]
    development: tuple[Flow, ...]
    comparison: tuple[Flow, ...]

    def flows(self):
        for j, school in enumerate(self.schools):
            yield school.flow
            yield self.development[j]
            if self.comparison:
                yield self.comparison[j]

    def actions(self) -> Iterator[tuple[int, policy.Result]]:
        for flow in self.flows():
            for r in flow.rows:
                yield flow.setting, r

    def choices(self) -> bytes:
        return table(
            CHOICES, chain.from_iterable(decisions(flow) for flow in self.flows())
        )


def prepare(include_test: bool) -> Campaign:
    schools, dev = [], []
    with source.opened(source.Scope.EARLIER) as data:
        for j in range(len(clock.SETTINGS)):
            school = learn(data, j)
            schools.append(school)
            dev.append(predict(data, j, school.model))
    comparison = ()
    if include_test:
        with source.opened(source.Scope.ISSUE) as data:
            comparison = tuple(
                predict(data, j, school.model) for j, school in enumerate(schools)
            )
    return Campaign(tuple(schools), tuple(dev), comparison)


def replay(published: Path) -> Campaign:
    expected = published.read_bytes()
    study = prepare(True)
    if study.choices() != expected:
        raise ValueError("the issued choices differ from the published decisions")
    return study


def table(header: str, rows: Iterable[tuple]) -> bytes:
    def line(values):
        return "\t".join("-" if v is None else str(v) for v in values) + "\n"

    fields = header.split()
    data = bytearray(line(fields).encode())
    for row in rows:
        if len(row) != len(fields):
            raise ValueError("table width")
        data.extend(line(row).encode())
    return bytes(data)


def private(study: Campaign, directory: Path) -> None:
    """Local only. Integer times, numerical readings, risk and sign."""
    directory.mkdir(exist_ok=True, mode=0o700)
    notices = [
        (
            f.setting,
            n.event.visit.index,
            n.offer.scan,
            int(n.offer.future),
            *(n.offer.ages if n.offer.ages else (-1, -1, -1)),
            n.offer.duration,
        )
        for f in study.flows()
        for n in f.notices
    ]
    np.save(
        directory / "notices.npy", np.asarray(notices, dtype=np.int64).reshape(-1, 8)
    )

    observations = []
    for f in study.flows():
        for obs in f.exposures:
            s = obs.session
            readings = (s.old, s.first, obs.receipt.result, obs.target)
            observations.append(
                (
                    f.setting,
                    s.trigger.visit.pair,
                    *(r.code for r in readings),
                    *(r.ppm for r in readings),
                    *(r.rms for r in readings[1:3]),
                    *(r.rank for r in readings[1:3]),
                    *(r.margin for r in readings[1:3]),
                    obs.receipt.value,
                )
            )
    np.save(
        directory / "exposures.npy",
        np.asarray(observations, dtype=np.float64).reshape(-1, 17),
    )

    forecasts = []
    for _, r in study.actions():
        forecasts.append(
            [
                (None, None)
                if a is None or a.forecast is None
                else (a.forecast.risk, a.forecast.signed)
                for a in (*r.choices, r.alternate)
            ]
        )
    np.save(
        directory / "forecasts.npy",
        np.asarray(forecasts, dtype=np.float64).reshape(-1, 22, 2),
    )


def save(study: Campaign, root: Path) -> None:
    root.mkdir(exist_ok=True, parents=True)
    (root / "choices.tsv").write_bytes(study.choices())
    (root / "fit.tsv").write_bytes(
        table(FIT, chain.from_iterable(map(fitting, study.schools)))
    )
    for filename, header, rows in (
        ("calendar", CALENDAR, calendar),
        ("ages", AGES, ages),
        ("quality", QUALITY, quality),
    ):
        (root / (filename + ".tsv")).write_bytes(
            table(header, chain.from_iterable(map(rows, study.flows())))
        )
    private(study, root / "private")


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("stage", choices=("earlier", "issue"))
    parser.add_argument("destination", type=Path)
    args = parser.parse_args()
    study = prepare(args.stage == "issue")
    save(study, args.destination)
    print(
        f"{sum(1 for _ in study.actions())} decision rows, {len(study.schools)} separate fits"
    )


if __name__ == "__main__":
    main()
