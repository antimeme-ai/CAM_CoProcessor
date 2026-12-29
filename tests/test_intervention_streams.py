"""Small independent binary fixtures for the CAMRANK1 exchange contract."""

import struct
import tempfile
import unittest
from pathlib import Path

import numpy as np

from scripts.interventions.learner import Training
from scripts.interventions.streams import Audit, Public, read


def _prefixes():
    # Build groups from physical observations, including the ring probe.
    for history, depth in enumerate((0, 5, 7, 5, 7)):
        by_y = {}
        for body in range(8):
            y = (3 - (body // 2) % 2) * max(0, depth - body % 2) // 3
            observation = (y, y if history >= 3 and body >= 4 else 0)
            by_y[observation] = by_y.get(observation, 0) | 1 << body
        for (y, _), mask in sorted(by_y.items()):
            yield history, mask, y


def _fixture(mode, *, m=2, stop=False):
    """Frame 12 fitting goals. Invent two effects with identical remaining work."""
    buf = bytearray(struct.pack("<8sIII", b"CAMRANK1", mode, 1, 264))
    for goal in range(1, 13):
        b = (goal - 1) % 5
        w = (3, 6, 6, 4, 18)[b]
        sites = (1, 2, 2, 2, 6)[b]
        dx, dy = ((0, 0), (8, 0), (10, 0), (8, 0), (9, 2))[b]
        allowed = 26 + 10 * ((goal - 1) // 5 % 2) + (0, 13, 13, 13, 5)[b]

        def summary(mask):
            n = mask.bit_count()
            return (n / 8, *((bits & mask).bit_count() / n for bits in (240, 204, 170)),
                    (1 + bool(b)) / 2, sites / 32, w / 512, 3 / 16, dx / 24, dy / 8,
                    (sites - (b == 3)) / sites if goal <= 10 else 0., allowed / 225)

        for h, mask, y in _prefixes():
            n = mask.bit_count()
            connected = n if not b else 0
            wide = (mask & 240).bit_count()
            paid = (n * 5 + wide * 8) * y
            buf.extend(struct.pack("<4I", goal, h, mask, m))
            groups = [[(0, mask)], [(j, sub) for j, sub in enumerate((15 & mask, 240 & mask)) if sub]][:m]
            results = []
            if mode <= 3:
                buf.extend(struct.pack("<12d", *summary(mask)))
            for i, branches in enumerate(groups):
                split = 0 if i == 0 else wide * (n - wide)
                if mode <= 3:
                    buf.extend(struct.pack("<5I9d", 226 + i, 0, 0, split, connected,
                                           0., 1 / 16, i / 4, 0., 0., 0.,
                                           split / max(1, n * (n - 1) // 2),
                                           (dx + dy) / 32, connected / n))
                words = [0] * 8
                for reading, sub in branches:
                    for j in range(8):
                        if sub & 1 << j:
                            words[j] = 1 + reading
                # The first candidate makes progress only on the second cut.
                if i == 0:
                    words = [v | (226 << 5) | (1 << 19) if v else 0 for v in words]
                results.append([0, 0, n * (w - (i == 0)), n * (2 - i), paid + n,
                                0, len(branches), 225 * len(branches), *words])
            if mode == 1:
                for branches in groups:
                    buf.extend(struct.pack("<2I", 0, len(branches)))
                for branches in groups:
                    for reading, sub in branches:
                        buf.extend(struct.pack("<2I12d", reading, sub.bit_count(), *summary(sub)))
            if mode == 3:
                buf.extend(struct.pack("<7I", n * w, paid, 225 + m, 226 if m else 0, 0, 1, 2))
                for row in results:
                    buf.extend(struct.pack("<16I", *row))
            if mode >= 4:
                codes = list(reversed(range(226, 226 + m))) if mode == 4 else []
                codes.extend([0] * (2 - len(codes)))
                total = sum(map(len, groups))
                outcome = results[0] if m and not stop else [0, 0, n * w, 0, paid] + [0] * 11
                buf.extend(struct.pack("<21I", *codes, 226 if m and not stop else 0,
                                       total, 225 * total, *outcome))
    return buf


class Streams(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.path = Path(tmp.name) / "rows.bin"

    def parse(self, blob, mode, fold=1):
        self.path.write_bytes(blob)
        return read(self.path, mode, fold)

    def rejected(self, mode, mutations, **kwargs):
        original = _fixture(mode, **kwargs)
        for offset, fmt, value in mutations:
            with self.subTest(mode=mode, offset=offset, value=value):
                changed = original.copy()
                struct.pack_into("<" + fmt, changed, offset, value)
                with self.assertRaises(ValueError):
                    self.parse(changed, mode)

    def test_public_columns_and_fitting_offsets(self):
        offer = self.parse(_fixture(2), 2)
        self.assertIsInstance(offer, Public)
        self.assertEqual(offer.keys.shape, (264, 3))
        self.assertEqual(offer.keys.dtype, np.uint32)
        np.testing.assert_array_equal(offer.keys[:6], [[1, 0, 255], [1, 1, 136], [1, 1, 68],
                                                      [1, 1, 34], [1, 1, 17], [1, 2, 204]])
        np.testing.assert_array_equal(offer.keys[-1], [12, 4, 16])
        np.testing.assert_array_equal(offer.sizes[:6], [8, 2, 2, 2, 2, 4])
        self.assertEqual(offer.sizes.sum(), 480)
        np.testing.assert_array_equal(offer.offsets, np.arange(265) * 2)
        np.testing.assert_array_equal(offer.info[1], [227, 0, 0, 16, 8])
        self.assertEqual(offer.u[1, 6], 16 / 28)
        self.assertEqual(offer.x[0, 6], 3 / 512)
        teach, labels = self.parse(_fixture(1), 1)
        self.assertIsInstance(labels, Training)
        for key in ("keys", "x", "offsets", "info", "u"):
            np.testing.assert_array_equal(getattr(teach, key), getattr(offer, key))
        self.assertIs(teach.x, labels.x)
        self.assertIs(teach.u, labels.u)
        np.testing.assert_array_equal(labels.branches[:5], [0, 1, 3, 4, 6])
        np.testing.assert_array_equal(labels.masses[:6], [8, 4, 4, 2, 1, 1])
        np.testing.assert_array_equal(labels.readings[:6], [0, 0, 1, 0, 0, 1])
        np.testing.assert_array_equal(labels.successor[:3, 1], [.5, 0., 1.])

    def test_audit_and_replay_layout(self):
        public, audit = self.parse(_fixture(3), 3)
        self.assertIsInstance(audit, Audit)
        self.assertEqual(audit.outcomes.shape, (528, 16))
        np.testing.assert_array_equal(audit.meta[1], [6, 36, 227, 226, 0, 1, 2])
        np.testing.assert_array_equal(audit.outcomes[1, 8:], [1] * 4 + [2] * 4)
        for mode in (4, 5):
            replay = self.parse(_fixture(mode), mode)
            self.assertEqual(replay.shape, (264, 25))
            self.assertEqual(replay.dtype, np.uint32)
            np.testing.assert_array_equal(replay[:, :3], public.keys)
            np.testing.assert_array_equal(replay[0, 4:6], [227, 226] if mode == 4 else [0, 0])
            np.testing.assert_array_equal(replay[:, 9:], audit.outcomes[::2])

    def test_short_lists_and_stop(self):
        for m in (1, 2):
            for mode in (4, 5):
                row = self.parse(_fixture(mode, m=m, stop=True), mode)[0]
                self.assertEqual(row[6], 0)
                self.assertEqual(row[11], 24)
                np.testing.assert_array_equal(row[17:], 0)

    def test_empty_root_catalogues_rejected_in_all_modes(self):
        for mode in range(1, 6):
            with self.subTest(mode=mode), self.assertRaises(ValueError):
                self.parse(_fixture(mode, m=0), mode)

    def test_headers_order_and_size(self):
        for mode in range(1, 6):
            stream = _fixture(mode)
            for data in (stream[:19], stream[:-1], stream + b"\0"):
                with self.subTest(mode=mode, size=len(data)), self.assertRaises(ValueError):
                    self.parse(data, mode)
            self.rejected(mode, [(0, "I", 0), (8, "I", 6), (12, "I", 3), (16, "I", 263),
                                 (20, "I", 2), (24, "I", 1), (28, "I", 254), (32, "I", 11186)])
        for mode, fold in ((0, 1), (3, 1), (2, 4), (2, 2), (1, 3), (True, 1), (2, 1.0)):
            with self.subTest(mode=mode, fold=fold), self.assertRaises(ValueError):
                self.parse(_fixture(2), mode, fold)
        offer = _fixture(2)
        step = 16 + 96 + 2 * 92
        for source in (1, 3):
            duplicate = offer.copy()
            duplicate[20 + 2 * step:36 + 2 * step] = offer[20 + source * step:36 + source * step]
            with self.assertRaises(ValueError):
                self.parse(duplicate, 2)

    def test_public_malformed(self):
        a = 36 + 96
        self.rejected(2, [(36, "d", float("nan")), (44, "d", 0.), (36 + 48, "d", 0.),
                          (a, "I", 0), (a + 92, "I", 226), (a + 92, "I", 11186),
                          (a + 4, "I", 2**32 - 1), (a + 8, "I", 1), (a + 12, "I", 29),
                          (a + 16, "I", 9), (a + 20, "d", float("inf")),
                          (a + 28, "d", .5), (a + 36, "d", .25), (a + 44, "d", .5),
                          (a + 68, "d", 1.), (a + 84, "d", 0.)])

    def test_guaranteed_completions_are_labeled_and_stop_immediately(self):
        # Make every body complete after the first opening. The complete
        # reading group contributes eight guaranteed declarations.
        a = 36 + 96
        end = a + 2 * 92
        teach = _fixture(1)
        audit = _fixture(3)
        for data in (teach, audit):
            struct.pack_into("<5I9d", data, a, 226, 24, 3, 0, 8,
                             0., 1 / 16, 0., 1., 1., 1., 0., 0., 1.)
        struct.pack_into("<7d", teach, end + 16 + 8 + 4 * 8, *([0.] * 7))
        with self.subTest(mode=1), self.assertRaises(ValueError):
            self.parse(teach, 1)
        struct.pack_into("<I", teach, end, 8)
        self.assertEqual(self.parse(teach, 1)[1].declarations[0], 8)
        finished = 1 | (1 << 24)
        paid_probe = finished | (1 << 5) | (1 << 19)
        struct.pack_into("<16I", audit, end + 28, 8, 8, 0, 16, 8, 8, 1, 225, *([paid_probe] * 8))
        with self.subTest(mode=3), self.assertRaises(ValueError):
            self.parse(audit, 3)
        struct.pack_into("<16I", audit, end + 28, 8, 8, 0, 8, 8, 0, 1, 0, *([finished] * 8))
        self.assertEqual(self.parse(audit, 3)[1].outcomes[0, 0], 8)

    def test_one_cut_cannot_finish_disjoint_components(self):
        # Goal 2 still has A and B unfinished in every body. Goal 1 used
        # two candidates per state and eight additional reading groups.
        public = 16 + 96 + 2 * 92
        label = 20 + 22 * (public + 16 + 2 * 104) + 8 * 104 + public
        self.rejected(1, [(label, "I", 1)])
        record = 20 + 22 * (public + 28 + 2 * 64) + public + 28
        audit = _fixture(3)
        word = 1 | (226 << 5) | (1 << 19) | (1 << 24)
        struct.pack_into("<16I", audit, record, 8, 8, 0, 16, 8, 0, 1, 225, *([word] * 8))
        with self.assertRaises(ValueError):
            self.parse(audit, 3)

    def test_span_and_work_are_consistent_with_unfinished_sites(self):
        self.rejected(2, [(132 + 20 + 7 * 8, "d", .5)])  # One required site has zero span.
        successor = 36 + 96 + 2 * 92 + 16 + 8
        self.rejected(1, [(successor + 5 * 8, "d", sites / 32) for sites in (0, 4)])

    def test_teach_malformed(self):
        a = 36 + 96 + 2 * 92
        b = a + 16
        self.rejected(1, [(a, "I", 9), (a + 4, "I", 0), (a + 12, "I", 2**32 - 1),
                          (b, "I", 17), (b + 4, "I", 7), (b + 8, "d", .5),
                          (b + 16, "d", 1.), (b + 56, "d", 0.), (b + 64, "d", float("nan")),
                          (b + 208, "I", 0), (b + 104, "I", 2), (b + 108, "I", 0)])
        data = _fixture(1)
        struct.pack_into("<I", data, 132 + 92 + 12, 15)
        struct.pack_into("<d", data, 132 + 92 + 68, 15 / 28)
        with self.assertRaises(ValueError):  # Split contradicts two groups of four.
            self.parse(data, 1)

    def test_posterior_counts_must_be_possible_subsets(self):
        data = _fixture(1)
        b = 36 + 96 + 2 * 92 + 16
        # Both posterior groups have four bodies. Their overall loss count
        # stays four, but only two narrow bodies can have zero loss.
        struct.pack_into("<d", data, b + 104 + 8 + 24, 0.)
        struct.pack_into("<d", data, b + 208 + 8 + 24, 1.)
        with self.assertRaises(ValueError):
            self.parse(data, 1)

    def test_admission_bound_and_immediate_completion(self):
        a = 36 + 96 + 2 * 92
        self.rejected(3, [(a + 8, "I", 226)])  # 225 probes plus two different cuts.
        data = _fixture(3)
        r = a + 28 + 64
        # Four bodies stop and declare immediately, despite zero completed
        # bodies in the public record. The other four take a second action.
        words = [1 | (1 << 24)] * 4 + [2 | (226 << 5) | (1 << 19)] * 4
        struct.pack_into("<16I", data, r, 4, 4, 12, 12, 8, 0, 2, 225, *words)
        with self.assertRaises(ValueError):
            self.parse(data, 3)

    def test_winner_must_beat_initial_stop(self):
        self.rejected(4, [(64, "I", 24)])
        self.rejected(5, [(64, "I", 24)])

    def test_audit_counts_and_active_words(self):
        a = 36 + 96 + 2 * 92
        r = a + 28
        self.rejected(3, [(a, "I", 23), (a + 4, "I", 1), (a + 8, "I", 11186),
                          (a + 12, "I", 228), (a + 16, "I", 228), (a + 20, "I", 2**32 - 1),
                          (r, "I", 1), (r + 4, "I", 9), (r + 8, "I", 0),
                          (r + 12, "I", 7), (r + 16, "I", 2**32 - 1), (r + 20, "I", 1),
                          (r + 24, "I", 2), (r + 28, "I", 0),
                          *((r + 32, "I", word) for word in
                            [0, 18, 1 | (1 << 25), 1 | (1 << 5), 1 | (1 << 19),
                             1 | (11186 << 5) | (1 << 19), 1 | (1 << 5) | (18 << 19),
                             1 | (1 << 24)]),
                          (r + 64 + 32, "I", 2),  # Same number of groups, changed split.
                          (r + (r - 20) + 128 + 32, "I", 1)])  # Absent body.

    def test_shared_branch_and_terminal_identity(self):
        # Same first reading, second action for every body. Two terminal groups.
        data = _fixture(3)
        r = 36 + 96 + 2 * 92 + 28
        word = 1 | (226 << 5)
        done = word | (2 << 19) | (1 << 24)
        pending = word | (1 << 19)
        struct.pack_into("<16I", data, r, 4, 4, 12, 16, 8, 0, 1, 225, *([done, pending] * 4))
        self.assertEqual(self.parse(data, 3)[1].outcomes[0, 0], 4)
        for changed in (pending + (1 << 5), pending + (1 << 19)):
            corrupt = data.copy()
            struct.pack_into("<I", corrupt, r + 36, changed)
            with self.assertRaises(ValueError):
                self.parse(corrupt, 3)

    def test_replay_work_and_padding(self):
        self.rejected(4, [(36, "I", 0), (40, "I", 227), (40, "I", 11186),
                          (44, "I", 228), (48, "I", 1), (52, "I", 224), (88, "I", 0)])
        self.rejected(4, [(40, "I", 227)], m=1)
        self.rejected(4, [(88, "I", 1), (68, "I", 1)], stop=True)
        self.rejected(5, [(36, "I", 226), (40, "I", 226), (44, "I", 11186),
                          (48, "I", 17), (52, "I", 2**32 - 1), (88, "I", 18)])
