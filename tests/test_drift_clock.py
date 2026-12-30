"""Read the schedule as the decision maker would have seen it."""

import os
import unittest
from dataclasses import replace
from zipfile import ZipFile

from scripts import corpus
from scripts.drift import clock as c

S = 10**9
NOW = 10 * 3600 * S


def ns(delta):
    return NOW + delta * S


def times(start, end, size=25):
    return tuple(start + (end - start) * i // (size - 1) for i in range(size))


class Service:
    def __init__(self, track=(), scans=()):
        self.track = track
        self.scans = scans
        self.calls = []

    def tracker_time(self, index, length):
        self.calls.append((0, index, length))
        return self.track[index - 1][:length]

    def scan_time(self, index):
        self.calls.append((1, index))
        return self.scans[index - 1]


def live(gaps):
    starts = [NOW]
    for g in gaps:
        starts.append(starts[-1] + g)
    return Service([(t,) for t in starts])


class Calendar(unittest.TestCase):
    def test_calendar(self):
        names = [
            c.LASER + "2024-01-31 16-00-00.parquet.gz",
            c.LASER + "2024-01-31 19-00-00.parquet.gz",
            c.LASER + "2024-01-31 22-00-01.parquet.gz",
            c.LASER + "2024-01-31 23-01-00.parquet.gz",
            c.LASER + "2024-02-01 00-00-00.parquet.gz",
            c.LASER + "2024-02-01 01-00-00.parquet.gz",
            c.LASER + "2024-02-01 02-00-00.parquet.gz",
        ]
        other = [
            "unknown.parquet.gz",
            c.LASER + ".gitkeep",
            c.LASER,
            "foreign/static.parquet.gz",
        ]
        track = c.labels(reversed(names + other), False)
        self.assertEqual([x.name for x in track], names)
        self.assertEqual(track[0].stamp, 1706716800000000000)
        visits = c.schedule(track)
        self.assertEqual([v.pair for v in visits], [1, 1, 2, 2, 3, 3, 0])
        self.assertEqual([v.run for v in visits], [1, 1, 2, 2, 3, 3, 3])
        self.assertEqual([v.order for v in visits], [0, 1, 0, 1, 0, 1, 2])
        self.assertEqual([v.index for v in visits], list(range(1, 8)))
        self.assertEqual([v.month for v in visits], [202401] * 4 + [202402] * 3)
        for extra in [
            names[0],
            names[0].replace("16-", "6-"),
            names[0] + "0",
            c.LASER + "bad.parquet.gz",
        ]:
            with self.assertRaises(ValueError):
                c.labels(names + [extra], False)
        scans = c.labels([c.PLATE + "2024-02-01T00-00.parquet"], True)
        self.assertEqual(scans[0].stamp, track[4].stamp)

    @unittest.skipUnless(os.environ.get("CAM_DRIFT"), "local calendar only")
    def test_original_calendar(self):
        with (
            ZipFile(corpus.verified_path(2312)) as laser,
            ZipFile(corpus.verified_path(2307)) as probe,
        ):
            schedule = c.inventory(laser.namelist(), probe.namelist())
            self.assertEqual(len(schedule.visits), 727)
            self.assertEqual(len(schedule.stems), 2875)
            with self.assertRaises(ValueError):
                c.inventory(laser.namelist(), [])
        expected = [
            (45, 4, 22, 20),
            (108, 5, 53, 26),
            (115, 3, 57, 23),
            (154, 24, 66, 20),
            (6, 1, 3, 3),
            (19, 1, 9, 9),
            (155, 30, 67, 20),
            (125, 7, 61, 38),
        ]
        # Derive the longest complete streak separately from the monthly totals.
        sequence = []
        for month in (*c.FIT, *c.DEVELOP, *c.TEST):
            block = [v for v in schedule.visits if v.month == month]
            runs = {v.run for v in block}
            pairs = {v.pair for v in block if v.pair}
            largest = max(
                sum(int(v.order % 2 == 1) for v in block if v.run == r) for r in runs
            )
            sequence.append((len(block), len(runs), len(pairs), largest))
        self.assertEqual(sequence, expected)
        self.assertEqual(len({v.pair for v in schedule.visits if v.pair}), 338)


def visits(n):
    return c.schedule(tuple(c.Label(str(i), ns(i * 60), 202312) for i in range(n)))


class Cadence(unittest.TestCase):
    def test_resets(self):
        # 4->5 is a tie, 5->7 resets before an anchor, 7->5 before a target.
        source = live([g * S for g in (4, 4, 4, 5, 5, 7, 7, 7, 5)])
        events = list(c.events(source, visits(10)))
        self.assertEqual(
            [t.since for t in events if t.visit.order % 2], [0, 1, 2, 0, 0]
        )
        self.assertEqual(
            [t.since for t in events if not t.visit.order % 2], [0, 1, 2, 0, 1]
        )
        self.assertEqual(events[5].previous, 5 * S)
        self.assertEqual(events[5].gap, 5 * S)
        self.assertEqual(events[5].elapsed, 22 * S)
        for extra, want in [(0, 1), (1, 0)]:
            last = list(c.events(live([4 * S, 4 * S, 5 * S + extra]), visits(4)))[-1]
            self.assertEqual(last.since, want)
        for extra, want in [(0, 1), (-1, 0)]:
            last = list(c.events(live([4 * S, 4 * S, 3 * S + extra]), visits(4)))[-1]
            self.assertEqual(last.since, want)

    def test_observed_gap_does_not_change_pair(self):
        data = live([(10800 * S) + 1])
        events = list(c.events(data, visits(2)))
        self.assertEqual(events[-1].visit.pair, 1)
        self.assertEqual(events[-1].gap, 10800 * S + 1)
        seq = visits(4)
        later = [*seq[:2], *[replace(v, run=2, order=v.order - 2) for v in seq[2:]]]
        out = list(c.events(live([S, S, S]), later))
        self.assertEqual((out[-1].since, out[-1].elapsed, out[-1].previous), (0, S, 0))

    def test_missing_pair_would_reverse_the_clock(self):
        full = visits(8)
        service = live([S] * 7)
        self.assertEqual(list(c.events(service, full))[-1].since, 3)
        with self.assertRaises(ValueError):
            list(c.events(service, full[:2] + full[4:]))

    def test_online(self):
        source = live([S, 2 * S, S])
        stream = c.events(source, visits(4))
        next(stream)
        event = next(stream)
        self.assertEqual(source.calls, [(0, 1, 1), (0, 2, 1)])
        self.assertEqual(event.gap, S)
        for t in (NOW, NOW - 1, None, -(2**63)):
            with self.assertRaises(ValueError):
                list(c.events(Service([(NOW,), (t,)]), visits(2)))


class Delivery(unittest.TestCase):
    def setUp(self):
        self.labels = (ns(-900), ns(-10))
        self.complete = times(ns(-899), ns(-120))
        self.pending = times(ns(40), ns(900))

    def offer(self, values, setting=0):
        service = Service(scans=values)
        result = c.offer(service, self.labels[: len(values)], NOW, c.SETTINGS[setting])
        return result, service.calls

    def test_unknown_announcement(self):
        early, calls = self.offer([self.complete])
        self.assertTrue(early.offered)
        self.assertEqual(early.ages, (899 * S, 249833333334, 120 * S))
        self.assertEqual(early.duration, 779 * S)
        self.assertEqual(calls, [(1, 1)])
        stamped, calls = self.offer([self.complete, self.pending])
        self.assertIsNone(stamped.ages)
        self.assertEqual(stamped.scan, 2)
        self.assertEqual(calls, [(1, 2)])
        self.assertTrue(stamped.future)
        observed, _ = self.offer([self.complete, self.pending], 8)
        self.assertEqual(observed, early)
        changed, _ = self.offer([self.complete, times(ns(40), ns(3601))])
        self.assertEqual(stamped, changed)
        # Once the scan has started it cannot be replaced by a previous one.
        observed, calls = self.offer([self.complete, times(NOW, ns(500))], 8)
        self.assertEqual(observed.scan, 2)
        self.assertEqual(calls, [(1, 2)])
        self.assertFalse(observed.offered)

    def test_exact_delivery_and_expiry(self):
        for delta, ok in [(0, True), (1, False)]:
            out, _ = self.offer([times(ns(-899), ns(-120) + delta)])
            self.assertEqual(out.offered, ok)
            self.assertEqual(out.ages is not None, ok)
        for delta, ok in [(0, True), (-1, False)]:
            out = c.offer(
                Service(scans=[times(ns(-5600), ns(-5400) + delta)]),
                (ns(-5600),),
                NOW,
                c.SETTINGS[0],
            )
            self.assertEqual(out.offered, ok)
            self.assertIsNotNone(out.ages)
        for bad in (
            (),
            self.complete[:24],
            (None, *self.complete[1:]),
            (ns(-910), *self.complete[1:]),
            (self.complete[1], *self.complete[1:]),
            self.complete + (NOW,),
        ):
            out, _ = self.offer([bad])
            self.assertFalse(out.offered)
            self.assertIsNone(out.ages)

    def test_shift_before_selecting(self):
        x, _ = self.offer([times(ns(-899), ns(-180)), self.pending], 2)
        self.assertEqual(x.scan, 1)
        self.assertEqual(x.ages[-1], 120 * S)
        x, _ = self.offer([self.complete, self.pending], 1)
        self.assertEqual(x.scan, 2)
        self.assertFalse(x.future)
        blank = c.offer(Service(scans=[self.complete]), (NOW + 1,), NOW, c.SETTINGS[0])
        self.assertEqual(blank.scan, 0)

    def test_pair_order(self):
        # T1 ends at 73 and is available at 193. Plate's stem is 180.
        def run(start, ready=73 * S, setting=0):
            source = Service(
                (times(NOW, NOW + ready, 11), (ns(1600),)),
                (self.complete, times(NOW + start, ns(1400))),
            )
            stamps = (ns(-900), ns(180))
            a, z = c.events(source, visits(2))
            frame = c.access(source, stamps, a, z, c.SETTINGS[setting])
            self.assertEqual(
                [row for row in source.calls if not row[0]],
                [(0, 1, 1), (0, 2, 1), (0, 1, 11)],
            )
            return frame

        self.assertTrue(run(220 * S).possible)
        self.assertFalse(run(193 * S).possible)
        self.assertTrue(run(193 * S + 1).possible)
        self.assertFalse(run(193 * S - 1).possible)
        self.assertFalse(run(220 * S, 1480 * S + 1).delivered)
        self.assertTrue(run(220 * S, 1480 * S).delivered)
        self.assertEqual(run(220 * S, 1480 * S + 1), run(220 * S, 4000 * S))
        a = run(220 * S)
        self.assertFalse(replace(a, before=a.after).possible)
        self.assertFalse(run(220 * S, setting=6).possible)
