"""A measurement can be scored even if no change could be computed."""

import unittest
from contextlib import nullcontext
from dataclasses import replace
from types import SimpleNamespace
from unittest.mock import patch

from scripts.drift import chord, clock, issue, outcomes, source
from tests.test_drift_clock import ns
from tests.test_drift_inputs import reading
from tests.test_drift_issue import Sequence
from tests.test_drift_policy import forecast


class Measured(Sequence):
    def __init__(self):
        super().__init__(source.Scope.SCORE)
        self.lower = [0.0, -4.0, 0.0, None, 0.0, 0.0, -7.0, 3.0]
        self.upper = [-1.0, 2.0, None, 5.0, 1.0, 0.0, None, 2.0]

    def tracker(self, index, upper=False):
        self.hits.append((index, upper))
        if index > 8:
            raise AssertionError("unpaired")
        r = reading((self.upper if upper else self.lower)[index - 1])
        return replace(
            r,
            variance=None if index == 6 else (0.52e-6) ** 2 * (9 if index % 2 else 16),
        )

    def tracker_time(self, index, length):
        if length != 36 or index > 8:
            raise AssertionError()
        return tuple(
            ns(index * 600 + j * 7 + int(j > 30))
            for j in range(35 if index == 6 else length)
        )


def as_study():
    f = issue.predict(Sequence(), 0, forecast())
    return SimpleNamespace(actions=lambda: ((0, r) for r in f.rows))


class Targets(unittest.TestCase):
    def test_measurement(self):
        data = Measured()
        book = outcomes.capture(data)
        self.assertEqual(len(book), 4)
        self.assertEqual(len(set(data.hits)), 16)
        self.assertEqual(book[1].lower.y, -4.0)
        self.assertEqual(book[1].upper.y, 3.0)
        self.assertEqual(book[1].lags, (175 * clock.SEC, 176 * clock.SEC) * 2)
        self.assertAlmostEqual(book[1].lower.scale, 5.0)
        self.assertIsNone(book[2].lower.y)
        self.assertIsNone(book[2].lower.scale)
        self.assertEqual(book[3].lower.y, 0.0)
        self.assertIsNone(book[3].lower.scale)
        self.assertEqual(book[3].lags[-2:], (None, None))
        self.assertEqual(book[4].lower.y, 10.0)
        self.assertIsNone(book[4].upper.y)
        with self.assertRaises(PermissionError):
            outcomes.capture(Sequence())
        earlier = Measured()
        earlier.book.visits = tuple(
            replace(v, month=202311) for v in earlier.book.visits
        )
        self.assertFalse(outcomes.capture(earlier))
        self.assertFalse(earlier.hits)

    def test_coverage(self):
        measured = Measured()
        measured.lower[6] = None
        session = outcomes.join(as_study(), outcomes.capture(measured))
        self.assertEqual(len(session.grid), 9)
        rows = session.grid[0, 3, 1]
        self.assertEqual([x.run for x in rows], [1, 2, 3, 4])
        self.assertEqual(
            [x.common for x in outcomes.select(rows, False, 202407)],
            [True, False, True, True],
        )
        self.assertEqual(
            [x.common for x in outcomes.select(rows, True, 202407)],
            [True, False, True, False],
        )
        upper = outcomes.select(rows, True, 0)
        self.assertFalse(upper[1].scorable(0))
        self.assertTrue(upper[1].scorable(1))
        self.assertTrue(upper[3].scorable(0))
        self.assertIsNone(upper[3].value.y)
        self.assertFalse(outcomes.select(rows, False, 0)[1].scorable(1))
        self.assertEqual(session.longest, 1)
        self.assertEqual(session.runs, (1, 2, 3, 4))
        self.assertFalse(outcomes.select(rows, True, 202405))
        self.assertFalse(outcomes.select(rows, False, 1))
        self.assertFalse(outcomes.select(rows, True, 0, only=5))

    def test_join(self):
        book = outcomes.capture(Measured())
        fail = book[1]
        for key in ("month", "pair", "index", "run"):
            with self.subTest(key=key), self.assertRaises(ValueError):
                outcomes.join(
                    as_study(),
                    {**book, 1: replace(fail, visit=replace(fail.visit, **{key: 8}))},
                )
        with self.assertRaises(ValueError):
            outcomes.join(as_study(), dict(list(book.items())[1:]))
        with self.assertRaises(ValueError):
            outcomes.join(as_study(), {**book, 5: fail})
        extra = as_study()
        duplicate = list(extra.actions())
        with self.assertRaises(ValueError):
            outcomes.join(
                SimpleNamespace(actions=lambda: [*duplicate, *duplicate]), book
            )
        with self.assertRaises(ValueError):
            outcomes.join(SimpleNamespace(actions=lambda: duplicate[:-1]), book)
        first = replace(fail.lower, y=None, anchor=chord.Status.COORDINATE, scale=None)
        with self.assertRaises(ValueError):
            outcomes.join(as_study(), {**book, 1: replace(fail, lower=first)})

    def test_omit(self):
        session = outcomes.join(as_study(), outcomes.capture(Measured()))
        work = session.grid[0, 3, 1]
        all_rows = outcomes.select(work, False, 0)
        self.assertTrue(all_rows[0].choices[20].verify)
        second = outcomes.select(work, False, 0, omit=2)
        self.assertFalse(second[0].choices[20].verify)
        self.assertEqual(second[0].choices[:20], all_rows[0].choices[:20])
        self.assertEqual(len(second), 3)
        first = outcomes.select(work, False, 202407, only=1)
        # A run contribution to the whole-month policy retains its donor.
        self.assertEqual(first, all_rows[:1])
        self.assertTrue(first[0].choices[20].verify)

    def test_must_issue_first(self):
        record = []

        def permitted(scope):
            record.append(1)
            self.assertEqual(scope, source.Scope.SCORE)
            return nullcontext(Measured())

        with patch.object(source, "opened", permitted):
            with patch.object(
                issue, "replay", side_effect=ValueError("different actions")
            ):
                with self.assertRaisesRegex(ValueError, "different actions"):
                    outcomes.evaluate(None)
                self.assertEqual(record, [])
            with patch.object(issue, "replay", return_value=as_study()):
                result = outcomes.evaluate(None)
                self.assertEqual(record, [1])
                self.assertEqual(result.longest, 1)
