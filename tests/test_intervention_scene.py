"""Small CAMVIEW1 fixtures with hand-specified depths and observation forks."""

import struct
import unittest
from dataclasses import dataclass

import numpy as np

from scripts.interventions.scene import Scene, command, read


def disc(i, wide=False):
    offsets = (0, 1, -1, 25, -25)
    if wide:
        offsets += (2, -2, 24, -24, 26, -26, 50, -50)
    return [i + d for d in offsets]


def word(first, code=0, last=-1, declared=False):
    return 1 + first | code << 5 | (1 + last) << 19 | declared << 24


# Enumerate all aligned pairs directly in row-major order.
_CENTERS = [25 * y + x for y in range(2, 7) for x in range(2, 23)]
_CATALOGUE = b"".join(struct.pack("<II", i, j) for i in _CENTERS for j in _CENTERS
                      if j - i in (0, 1, 2, 3, 4, 25, 50, 75, 100))


@dataclass
class Fixture:
    key: tuple
    info: np.ndarray
    stop: tuple
    outcomes: np.ndarray

    def __post_init__(self):
        n = self.key[2].bit_count()
        self.lower, self.upper = np.zeros((2, 225), np.uint8)
        self.upper[disc(104, True)] = 7
        self.initial = np.zeros((n, 225), np.uint8)
        self.grids = np.zeros((len(self.info), n, 2, 225), np.uint8)

    def wire(self):
        stop = (0, 0, self.stop[0], 0, self.stop[1], 0, 0, 0, *([0] * 8))
        parts = [struct.pack("<8s4I", b"CAMVIEW1", *self.key, len(self.info)), _CATALOGUE,
                 self.lower.tobytes(), self.upper.tobytes(), self.initial.tobytes(),
                 struct.pack("<17I", 0, *stop), self.initial.repeat(2, axis=0).tobytes()]
        for info, row, grids in zip(self.info, self.outcomes, self.grids):
            parts.extend((struct.pack("<17I", info[0], *row), grids.tobytes()))
        return b"".join(parts)

    def parse(self, data=None):
        return read(self.wire() if data is None else data, self.key, self.info,
                    self.outcomes, self.stop)


def two_dwells():
    row = [1, 1, 0, 2, 50, 0, 1, 357, word(5, 3380, 5, True), *([0] * 7)]
    f = Fixture((1461, 3, 1), np.array([[3225, 10, 10, 0, 1]]), (15, 25), np.array([row]))
    f.lower[[62, 112, 114]] = 5
    f.upper[disc(112, True)] = 5
    f.initial[0, disc(104)] = 5
    f.grids[0, 0] = f.initial[0]
    f.grids[0, 0, :, disc(87)] = 5
    f.grids[0, 0, 1, disc(113)] = 5
    return f


def overlap():
    # 2690 sweeps 12..14. 2695 dwells at 13 then sweeps the same interval.
    info = np.array([[2690, 28, 1, 20, 8], [2695, 8, 1, 20, 8]])
    a = [word(4, 63, 0), word(3, 63, 0), word(2, 3375, 4), word(2, 3375, 3)]
    b = [word(4, 2005, 4), word(3, 2690, 3), word(2, 4060, 4), word(2, 4060, 3)]
    rows = np.array([[2, 4, 24, 16, 444, 4, 3, 2147, *a,
                      word(4, 63, 4, True), word(3, 63, 3, True), *a[2:]],
                     [0, 4, 24, 16, 428, 0, 3, 2152, *b, *b]])
    f = Fixture((916, 0, 255), info, (56, 0), rows)
    f.lower[[110, 112, 116]] = (3, 1, 3)
    for i in (112, 113, 114):
        f.upper[disc(i, True)] = 4
    for j in range(8):
        dwell = disc(113, j >= 4)
        sweep = [site for i in (112, 113, 114) for site in disc(i, j >= 4)]
        d = (4, 3, 2, 2)[j % 4]
        f.grids[0, j, 0, sweep] = d
        f.grids[0, j, 1, sweep] = (4, 3, 4, 3)[j % 4]
        f.grids[1, j, 0, dwell] = d
        f.grids[1, j, 1, sweep] = (3, 3, 4, 3)[j % 4]
        if d == 4:
            f.grids[1, j, 1, dwell] = 4
    return f


def ring():
    row = [2, 2, 0, 4, 208, 2, 2, 606, word(0, 4053, 6, True), 0, 0, 0,
           word(5, 4058, 6, True), 0, 0, 0]
    f = Fixture((941, 1, 17), np.array([[55, 0, 0, 1, 2]]), (26, 90), np.array([row]))
    f.lower[[110, 112, 114]] = (6, 1, 6)
    f.upper[disc(112, True)] = 6
    f.initial[0, disc(104)] = 5
    f.initial[1, disc(104, True)] = 5
    f.grids[0, :, 0] = f.grids[0, :, 1] = f.initial
    for i in (111, 112, 113):
        f.grids[0, 0, 1, disc(i)] = 6
    f.grids[0, 1, 1, disc(112, True)] = 6
    return f


class TestScene(unittest.TestCase):
    def test_command_catalogue(self):
        for code, action in ((0, (0, 0, 0, 0)), (1, (1, 0, 0, 0)), (55, (1, 54, 54, 0)),
                             (225, (1, 224, 224, 0)), (226, (2, 52, 52, 1)),
                             (3231, (2, 87, 137, 5)), (4744, (2, 112, 113, 7)),
                             (11185, (2, 172, 172, 16))):
            self.assertEqual(command(np.uint32(code)), action)
        for invalid in (-1, 11186, True, 2.1, "1"):
            with self.assertRaises(ValueError):
                command(invalid)

    def test_ring_probe_and_free_stop(self):
        f = ring()
        s = f.parse()
        self.assertIsInstance(s, Scene)
        self.assertEqual(s.surfaces.shape, (2, 2, 2, 225))
        np.testing.assert_array_equal(s.lower, f.lower)
        np.testing.assert_array_equal(s.upper, f.upper)
        np.testing.assert_array_equal(s.initial, f.initial)
        np.testing.assert_array_equal(s.surfaces[1:], f.grids)
        np.testing.assert_array_equal(s.surfaces[0], f.initial[:, None].repeat(2, axis=1))
        np.testing.assert_array_equal(s.codes, [0, 55])
        np.testing.assert_array_equal(s.outcomes[0], [0, 0, 26, 0, 90] + [0] * 11)
        np.testing.assert_array_equal(s.masks, [[[17, 17], [17, 17]], [[1, 1], [16, 16]]])

    def test_916_endpoint_can_be_deeper_than_the_new_floor(self):
        f = overlap()
        s = f.parse()
        np.testing.assert_array_equal(s.masks[:, 4], [[255, 255], [17, 16], [17, 17]])
        np.testing.assert_array_equal(s.surfaces[2, 4, 1, [110, 114, 116]], [3, 4, 3])
        # Final reading three follows both two and three on opening 2690.
        np.testing.assert_array_equal(s.masks[1, [5, 3]], [[34, 32], [204, 136]])
        self.assertEqual(s.outcomes[2, 1], 4)
        self.assertEqual(s.outcomes[2, 0], 0)
        # Keep all endpoint readings fixed. Preserve optional removal while
        # giving two fresh sites on the same sweep incompatible depths.
        f.grids[1, 4, 1, [62, 64]] = [2, 4]
        with self.assertRaises(ValueError):
            f.parse()

    def test_1461_optional_removal_cannot_move_outside_the_second_disc(self):
        f = two_dwells()
        s = f.parse()
        self.assertEqual(s.outcomes[1, 4], 50)
        self.assertEqual(np.count_nonzero(s.surfaces[1, 0, 1] != s.surfaces[1, 0, 0]), 3)
        f.grids[0, 0, 1, [138, 137]] = [0, 5]
        with self.assertRaises(ValueError):
            f.parse()

    def test_1146_early_stop_has_no_second_reading(self):
        words = [word(7, declared=True), word(6, 5428, 7, True),
                 word(4, 6113, 7, True), word(4, 6113, 6)]
        row = [6, 6, 2, 14, 424, 0, 3, 1937, *words, *words]
        f = Fixture((1146, 0, 255), np.array([[4743, 50, 5, 20, 8]]),
                    (64, 0), np.array([row]))
        f.lower[[111, 112]] = [1, 7]
        for i in (112, 113, 114):
            f.upper[disc(i, True)] = 7
        for j in range(8):
            f.grids[0, j, 0, disc(112, j >= 4)] = (7, 6, 4, 4)[j % 4]
            f.grids[0, j, 1, disc(112, j >= 4)] = (7, 7, 7, 6)[j % 4]
        s = f.parse()
        np.testing.assert_array_equal(s.masks[1, [0, 2, 3]], [[17, 17], [204, 68], [204, 136]])
        f.outcomes[0, 8] |= 1 << 19
        with self.assertRaises(ValueError):
            f.parse()

    def test_exact_framing_catalogue_and_audit(self):
        f = ring()
        data = f.wire()
        malformed = [data[:-1], data + b"x"]
        # Magic, key, representative count, an unused segment, stop, opening,
        # losing effort and a final observation all carry independent meaning.
        record = len(data) - 68 - 900
        for offset in (0, 8, 12, 16, 20, 24 + 684 * 8, record - 968,
                       record, record + 32, record + 38):
            bad = bytearray(data)
            bad[offset] ^= 1
            malformed.append(bytes(bad))
        for i, bad in enumerate(malformed):
            with self.subTest(i=i), self.assertRaises(ValueError):
                f.parse(bad)

    def test_case_key_is_an_integer_triple(self):
        f = two_dwells()
        for key in (np.asarray(f.key, float), np.asarray(f.key)[:, None], None):
            with self.subTest(key=key), self.assertRaises(ValueError):
                read(f.wire(), key, f.info, f.outcomes, f.stop)

    def test_impossible_calibration_and_altered_bounds(self):
        for kind in range(5):
            f = two_dwells()
            if kind == 0:
                f.key = (1461, 1, 1)  # This mask requires the additional probe.
            if kind == 1:
                f.initial[0, [103, 102]] = [0, 5]
            if kind == 2:
                f.upper[0] = 1  # Uncut protected site.
            if kind == 3:
                f.lower[62] = 6
            if kind == 4:
                f.upper[62] = 4
            with self.subTest(kind=kind), self.assertRaises(ValueError):
                f.parse()

    def test_consistent_wire_corruption_fails_physical_checks(self):
        for kind in range(9):
            f = ring()
            if kind == 0:
                f.outcomes[0, 8] ^= 1  # Zero is encoded by one.
            if kind == 1:
                f.outcomes[0, 12] ^= 1 << 19
            if kind == 2:
                f.outcomes[0, 0] -= 1
                f.outcomes[0, 8] ^= 1 << 24
            if kind == 3:
                f.outcomes[0, 4] -= 1
            if kind == 4:
                f.grids[0, 0, 0, 103] = 4  # Probe changed a site.
            if kind == 5:
                f.stop = (26, 89)
            if kind == 6:
                f.info[0, 1] += 1
            if kind == 7:
                f.outcomes[0, 9] = 1  # Absent body.
            if kind == 8:
                f.outcomes[0, 2] += 1
            with self.subTest(kind=kind), self.assertRaises(ValueError):
                f.parse()
