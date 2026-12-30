"""Unknown measurements and unreleased timing must be indistinguishable."""

import math
import unittest
from dataclasses import replace
from types import SimpleNamespace

import numpy as np

from scripts.drift import chord, clock, inputs, source
from tests.test_drift_clock import NOW, Service, ns, times, visits


def reading(v):
    if v is None:
        return chord.Reading(chord.Status.COORDINATE)
    return chord.Reading(chord.Status.VALUE, float(v))


class Stream(Service):
    def __init__(
        self,
        current=3,
        scan=-7,
        laser=-4,
        delivery=50,
        first=10,
        scope=source.Scope.EARLIER,
    ):
        super().__init__(
            (times(NOW, ns(delivery), 11), (ns(1600),), (ns(3200),)),
            (times(ns(-600), ns(-180)), times(ns(240), ns(1420))),
        )
        self.book = SimpleNamespace(stems=(ns(-600), ns(200)), visits=visits(3))
        self.scope = scope
        self.months = clock.FIT
        self.scanned = [first, scan]
        self.hits = []
        self.anchor = laser
        self.final = current

    def scan(self, index):
        self.hits.append((1, index))
        return reading(self.scanned[index - 1])

    def tracker(self, index):
        self.hits.append((0, index))
        if index == 2 and self.scope == source.Scope.ISSUE:
            raise AssertionError("outcome read while issuing")
        return reading((self.anchor, self.final)[index - 1])


def take(data):
    return next(inputs.sessions(data, clock.SETTINGS[0], (202312,), []))


class Observations(unittest.TestCase):
    def test_feature_positions_and_purchase(self):
        data = Stream()
        q = take(data)
        self.assertEqual(data.hits, [(0, 1), (1, 1)])
        h = q.history
        self.assertTrue(h.eligible)
        self.assertTrue(h.cadence)
        k = h.features(inputs.K)
        L = math.log1p
        self.assertEqual(k, (L(1600), 0.0, L(1600), 0.0, 0.0, 0.0, 1.0, 0.0))
        t = (
            *k,
            1.0,
            1.0,
            L(420),
            L(600),
            L(250),
            L(180),
            1.0,
            1.0,
            L(1180),
            L(1360),
            L(376.666666667),
            L(180),
            1.0,
            1.0,
            1.0,
        )
        np.testing.assert_allclose(h.features(inputs.T), t, rtol=0, atol=1.0e-12)
        np.testing.assert_allclose(
            h.features(inputs.L), (*t, -4.0, 4.0), rtol=0, atol=1.0e-12
        )
        np.testing.assert_allclose(
            h.features(inputs.P),
            (*t, -4.0, 4.0, 1.0, 10.0, 10.0, 1.0),
            rtol=0,
            atol=1.0e-12,
        )
        with self.assertRaises(ValueError):
            h.features(inputs.Q)
        with self.assertRaises(ValueError):
            h.features(inputs.T, -17.0)
        self.assertEqual(h.features(inputs.Q, -17.0)[-2:], (-17.0, 17.0))
        self.assertIsNone(inputs.buy(data, q, False).value)
        self.assertEqual(data.hits, [(0, 1), (1, 1)])
        r = inputs.buy(data, q, True)
        self.assertEqual(r.value, -17.0)
        self.assertTrue(r.charged)
        self.assertEqual(data.hits, [(0, 1), (1, 1), (1, 2)])
        self.assertIsNone(inputs.buy(data, q, False).value)
        self.assertEqual(len(data.hits), 3)

    def test_censoring(self):
        first = take(Stream()).history
        for v in [2.0, -4.0, None, 0.0, 1.0e4]:
            f = Stream(current=v, scan=v, scope=source.Scope.ISSUE)
            row = take(f)
            self.assertEqual(first, row.history)
            self.assertFalse(inputs.buy(f, row, False).charged)
            r = inputs.buy(f, row, True)
            self.assertTrue(r.charged)
            self.assertEqual(r.value, None if v is None else v - 10.0)
            self.assertEqual(row.history, first)

    def test_late(self):
        a, b = Stream(delivery=1481), Stream(delivery=3400, laser=None)
        u, v = take(a), take(b)
        self.assertEqual(u.history, v.history)
        self.assertEqual(a.hits, b.hits)
        self.assertEqual(b.hits, [(1, 1)])
        self.assertTrue(u.history.forced)
        self.assertFalse(u.history.eligible)
        self.assertTrue(u.access.before.offered)
        with self.assertRaises(ValueError):
            inputs.buy(b, v, True)
        early = Stream(laser=None)
        self.assertTrue(take(early).history.forced)
        self.assertEqual(early.hits, [(0, 1), (1, 1)])

    def test_sequence_and_status(self):
        good, bad = Stream(), Stream(first=None)
        a, b = take(good).history, take(bad).history
        self.assertTrue(a.eligible)
        self.assertFalse(b.eligible)
        self.assertEqual(a.features(inputs.L), b.features(inputs.L))
        self.assertEqual(b.features(inputs.P)[-4:], (0.0, 0.0, 0.0, 0.0))
        z = Stream()
        z.scans = (z.scans[0], times(ns(209), ns(2000)))
        self.assertFalse(take(z).history.eligible)

    def test_announcement_is_private(self):
        a = Stream()
        b = Stream()
        a.book.stems = b.book.stems = (ns(-600), ns(1570))
        a.scans = (a.scans[0], times(ns(1598), ns(2300)))
        b.scans = (b.scans[0], times(ns(1601), ns(3601)))
        x, y = take(a), take(b)
        self.assertNotEqual(x.access.after.future, y.access.after.future)
        self.assertEqual(x.history, y.history)
        self.assertEqual(x.history.features(inputs.T)[14:], (0.0,) * 9)
        self.assertEqual(x.history.features(inputs.P), y.history.features(inputs.P))

    def test_no_lookahead(self):
        data = Stream()
        log = []
        runs = inputs.sessions(data, clock.SETTINGS[0], (202312,), log)
        next(runs)
        self.assertEqual(len(log), 2)
        self.assertNotIn((0, 3, 1), data.calls)
        self.assertEqual(list(runs), [])
        self.assertEqual(len(log), 3)
        self.assertIn((0, 3, 1), data.calls)
        self.assertNotIn((0, 3), data.hits)
        self.assertFalse(log[-1].event.visit.pair)

    def test_last_unpaired_offer(self):
        data = Stream()
        data.book.stems += (ns(3180),)
        data.scans += (times(ns(3205), ns(3900)),)
        log = []
        list(inputs.sessions(data, clock.SETTINGS[0], (202312,), log))
        self.assertIn((1, 3), data.calls)
        self.assertTrue(log[-1].offer.future)
        self.assertFalse(log[-1].offer.offered)
        self.assertNotIn((1, 3), data.hits)
        self.assertNotIn((0, 3), data.hits)

    def test_training_rows(self):
        data = Stream()
        example = inputs.training(data, take(data))
        self.assertEqual(example.y, 7.0)
        self.assertEqual(example.x, -17.0)
        self.assertEqual(example.run, 1)
        self.assertEqual(example.month, 202312)
        self.assertEqual(data.hits, [(0, 1), (1, 1), (1, 2), (0, 2)])
        for k in (source.Scope.ISSUE, source.Scope.SCORE):
            sample = Stream(scope=k)
            with self.assertRaises(PermissionError):
                inputs.training(sample, take(sample))
            self.assertNotIn((0, 2), sample.hits)
            self.assertNotIn((1, 2), sample.hits)
        for month in (*clock.DEVELOP, *clock.TEST):
            sub = Stream()
            event = take(sub)
            held = replace(
                event,
                trigger=replace(
                    event.trigger, visit=replace(event.trigger.visit, month=month)
                ),
            )
            with self.assertRaises(PermissionError):
                inputs.training(sub, held)
        invalid = Stream(current=None)
        row = inputs.training(invalid, take(invalid))
        self.assertEqual(row.x, -17.0)
        self.assertIsNone(row.y)
        self.assertIn((1, 2), invalid.hits)
