"""Exercise the offer, fit and issue operation without the metrology files."""

import tempfile
import unittest
from dataclasses import replace
from pathlib import Path
from types import SimpleNamespace
from unittest.mock import patch

import numpy as np

from scripts.drift import chord, clock, inputs, issue, source
from tests.test_drift_clock import Service, ns, times
from tests.test_drift_inputs import Stream, reading, take
from tests.test_drift_policy import forecast


class Sequence(Service):
    """Four pairs. Two valid readings, one failure and one late anchor."""

    def __init__(self, scope=source.Scope.ISSUE, month=202407):
        self.scope = scope
        self.months = (
            clock.FIT + clock.DEVELOP if scope == source.Scope.EARLIER else clock.TEST
        )
        stamps, track, scans, visits = [], [], [], []
        for j in range(4):
            q = j * 20000
            stamps.extend((ns(q - 600), ns(q + 200)))
            track.extend(
                (times(ns(q), ns(q + (50 if j < 3 else 1590)), 11), (ns(q + 1600),))
            )
            scans.extend(
                (times(ns(q - 600), ns(q - 180)), times(ns(q + 240), ns(q + 1420)))
            )
            visits.extend(
                clock.Visit(2 * j + k + 1, month, j + 1, k, j + 1) for k in (0, 1)
            )
        visits.append(clock.Visit(9, month, 4, 2, 0))
        stamps.append(ns(63180))
        track.append((ns(63200),))
        scans.append(times(ns(63250), ns(63700)))
        super().__init__(track, scans)
        self.book = SimpleNamespace(stems=tuple(stamps), visits=tuple(visits))
        self.on_fit = month in clock.FIT
        self.hits = []

    def tracker(self, index):
        if not (self.on_fit and not index % 2) and index not in (1, 3, 5):
            raise AssertionError("withheld anchor or later outcome")
        self.hits.append(-index)
        return reading([0, 2.5, 0, 4.5, 0, 5, 0, 2][index - 1])

    def scan(self, index):
        trigger = next(c[1] for c in reversed(self.calls) if c[0] == 0 and c[2] == 1)
        if index > 7 or trigger != 2 * ((index + 1) // 2):
            raise AssertionError("attempted purchase after advancing the clock")
        self.hits.append(index)
        value = (0, 1 if self.on_fit else 0, 0, 2 if self.on_fit else 4, 0, None, 0)[
            index - 1
        ]
        r = reading(value)
        if r.valid:
            r = replace(r, rms=0.01, margin=0.03, rank=1, stable=index != 4)
        return r


class Decisions(unittest.TestCase):
    def test_grid(self):
        for scope, month in (
            (source.Scope.ISSUE, 202407),
            (source.Scope.EARLIER, 202406),
        ):
            data = Sequence(scope, month)
            issued = issue.predict(data, 0, forecast())
            self.assertEqual(len(issued.notices), 9)
            self.assertEqual(data.hits, [-1, 1, 2, -3, 3, 4, -5, 5, 6, 7])
            self.assertEqual(len(issued.rows), 36)
            self.assertTrue(
                all(
                    length == 1
                    for kind, index, *rest in data.calls
                    if kind == 0 and index % 2 == 0
                    for length in rest
                )
            )
            table = list(issue.decisions(issued))
            self.assertEqual(len(table), 36)
            keep = [line for line in table if line[4:6] == (3, 1)]
            self.assertEqual(
                [x[:4] for x in keep], [(0, month, r, r) for r in range(1, 5)]
            )
            a, b, failed, late = keep
            self.assertEqual(a[6:10], (1, 0, 1, 1))
            self.assertEqual(a[10], sum(2**j for j in (9, 10, 11, 12, 14, 18, 19, 20)))
            self.assertEqual(a[11] >> 20, 1)
            self.assertEqual(b[11] >> 20, 0)
            for k in (9, 10, 11, 12, 14):
                self.assertEqual((a[12] >> k) & 1, 1)
            for k in (12, 14):
                self.assertEqual((a[13] >> k) & 1, 1)
            self.assertEqual(a[14:], (0, 2, 0))
            self.assertEqual(b[14:], (0, 1, 1))
            self.assertEqual(failed[6:11], (1, 0, 1, 0, a[10]))
            self.assertEqual(failed[-2:], (0, -1))
            self.assertEqual(late[6:12], (1, 1, 0, 0, 0, 2**21 - 1))
            self.assertTrue(all(type(v) is int for row in table for v in row))

    def test_report(self):
        ui = issue.predict(Sequence(), 0, forecast())
        (row,) = list(issue.calendar(ui))
        self.assertEqual(
            row, (0, 202407, 9, 4, 4, 1, 9, 1, 1, 0, 8, 4, 4, 3, 0, 0, 3, 3, 2)
        )
        audit = list(issue.quality(ui))
        # ordered by anchor tracker, anchor plate and new plate
        self.assertEqual(audit[0][:9], (0, 202407, 0, 3, 1, 0, 0, 0, 0))
        self.assertEqual(audit[2][:9], (0, 202407, 2, 2, 1, 0, 0, 1, 0))
        self.assertEqual(audit[2][-4:], (0.01, 1, 0.03, 1))
        ranges = list(issue.ages(ui))
        self.assertEqual(ranges[0], (0, 202407, 0, 8, 600, 980, 1360))
        self.assertEqual(ranges[-1], (0, 202407, 3, 8, 420, 800, 1180))
        # With 900 s processing, all announced plate results remain pending.
        slow = issue.predict(Sequence(), 6, forecast())
        self.assertEqual(next(issue.ages(slow)), (6, 202407, 0, 0, None, None, None))
        self.assertEqual(next(issue.calendar(slow))[7:12], (1, 9, 0, 0, 0))

    def test_learn(self):
        s = Sequence(source.Scope.EARLIER, 202312)
        school = issue.learn(s, 0)
        self.assertEqual(s.hits, [-1, 1, 2, -2, -3, 3, 4, -4, -5, 5, 6, -6, 7, -8])
        self.assertEqual([f.run for f in school.model.folds], [1, 2, 3])
        self.assertEqual([f.gain[1] for f in school.model.folds], [0, 0, 0])
        self.assertEqual(len(school.flow.rows), 0)
        self.assertEqual(len(school.flow.exposures), 4)
        self.assertEqual(
            school.flow.exposures[2].receipt.result.code, chord.Status.COORDINATE
        )
        info = list(issue.fitting(school))
        self.assertEqual(len(info), 3)
        self.assertEqual(info[1][:10], (0, 3, 4, 3, 3, 3, 3, 2, 2, 0))
        self.assertEqual(info[1][10:14], (0, 0, 3, 0))
        self.assertEqual(info[1][-2:], (1, 0))
        empty = issue.learn(Sequence(source.Scope.EARLIER, 202311), 6)
        self.assertEqual(next(issue.fitting(empty))[5:10], (0,) * 5)
        self.assertEqual(next(issue.fitting(empty))[-2:], (0, 0))
        with self.assertRaises(PermissionError):
            issue.learn(Sequence(), 0)
        with self.assertRaises(PermissionError):
            issue.predict(Sequence(source.Scope.SCORE), 0, forecast())

    def test_purchase_for_training(self):
        data = Stream()
        lesson = inputs.lesson(data, take(data))
        self.assertEqual(lesson.example.y, 7)
        self.assertEqual(lesson.receipt.value, -17)
        self.assertEqual(lesson.target.ppm, 3)
        self.assertEqual(data.hits.count((1, 2)), 1)

    def test_fresh_comparison(self):
        opened = []

        def archive(scope):
            opened.append(scope)
            from contextlib import nullcontext

            return nullcontext(
                Sequence(scope, 202407 if scope == source.Scope.ISSUE else 202312)
            )

        with patch.object(source, "opened", archive):
            trial = issue.prepare(False)
            self.assertEqual(opened, [source.Scope.EARLIER])
            self.assertEqual(len(trial.schools), 9)
            self.assertEqual(len(list(trial.actions())), 0)
            opened.clear()
            full = issue.prepare(True)
            self.assertEqual(opened, [source.Scope.EARLIER, source.Scope.ISSUE])
            self.assertEqual(len(list(full.actions())), 9 * 36)
            with tempfile.TemporaryDirectory() as temp:
                root = Path(temp)
                issue.save(full, root)
                path = root / "choices.tsv"
                values = path.read_bytes()
                self.assertEqual(len(values.splitlines()), 9 * 36 + 1)
                for line in values.splitlines()[1:]:
                    self.assertEqual(len(list(map(int, line.split(b"\t")))), 17)
                for name in ("fit", "calendar", "ages", "quality"):
                    self.assertTrue((root / f"{name}.tsv").stat().st_size > 100)
                directory = root / "private"
                self.assertEqual(
                    np.load(directory / "forecasts.npy").shape, (9 * 36, 22, 2)
                )
                self.assertEqual(len(np.load(directory / "notices.npy")), 2 * 9 * 9)
                self.assertEqual(len(np.load(directory / "exposures.npy")), 2 * 9 * 4)
                self.assertEqual(len(list(issue.replay(path).actions())), 9 * 36)
                path.write_bytes(values[:-3] + b"0\n")
                with self.assertRaisesRegex(ValueError, "published"):
                    issue.replay(path)
                self.assertNotIn(source.Scope.SCORE, opened)

    def test_calendar_cannot_be_relabelled(self):
        for month in (202312, 202406):
            data = Sequence(source.Scope.EARLIER, month)
            s = next(inputs.sessions(data, clock.SETTINGS[0], (month,), []))
            original = tuple(data.hits)
            v = s.trigger.visit
            for fake in (
                replace(v, month=202311),
                replace(v, month=202311, index=0),
                replace(v, run=1234),
                data.book.visits[0],
                data.book.visits[-1],
            ):
                with (
                    self.subTest(month=month, visit=fake),
                    self.assertRaises(PermissionError),
                ):
                    inputs.lesson(
                        data, replace(s, trigger=replace(s.trigger, visit=fake))
                    )
            self.assertEqual(tuple(data.hits), original)

    def test_november_coverage(self):
        novice = issue.learn(Sequence(source.Scope.EARLIER, 202311), 0)
        self.assertIn("november_matched_runs", issue.FIT.split())
        self.assertEqual(next(issue.fitting(novice))[-3:], (2, 1, 1))
        self.assertEqual(
            issue.FIT.split()[-2:], ["slope_defined", "november_slope_defined"]
        )
