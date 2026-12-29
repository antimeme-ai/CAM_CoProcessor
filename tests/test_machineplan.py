"""Small synthetic solids, archives and hand-calculated held-out errors."""

import io
import json
import math
import struct
import unittest
from zipfile import ZipFile

from scripts import machineplan as mp


def tetrahedron(width, shift=0, reverse=False):
    # Perpendicular edges of lengths width, 2 and 3 give volume width.
    points = [(shift, shift, shift), (shift + width, shift, shift),
              (shift, shift + 2, shift), (shift, shift, shift + 3)]
    data = bytearray(b"solid".ljust(80) + struct.pack("<I", 4))
    for face in [(1, 2, 3), (0, 3, 2), (0, 1, 3), (0, 2, 1)]:
        a, b, c = (points[i] for i in face)
        if reverse:
            b, c = c, b
        data.extend(struct.pack("<12fH", 1, 0, 0, *a, *b, *c, 23))
    return bytes(data)


def archive(middle=80, last=105, seq=1, first="AREA_MILL"):
    data = io.BytesIO()
    directory = "featured_part_00017/"
    with ZipFile(data, "w") as z:
        z.writestr(directory + "000_BLANK.stl", tetrahedron(100))
        operations = []
        prior = 100
        for i, (tool, subtype, volume) in enumerate(
            [("A_3", first, middle), ("B_4", "SPOT_DRILLING", last)]
        ):
            operations.append(dict(sequence_number=seq if i else 0, type="SurfaceContour",
                                   tool_name=tool, volume_mm3=volume,
                                   volume_removed_mm3=abs(prior - volume)))
            prior = volume
            base = directory + f"{i + 1:03}_{tool}"
            z.writestr(base + ".stl", tetrahedron(volume))
            template = ("\ufeffTemplate Type: mill_contour  \r\n"
                        f"Template Subtype: {subtype}  \r\n"
                        "Template Type: Library\r\nTemplate Subtype: DRILLING\r\n")
            z.writestr(base + "_details.txt", template)
        record = {"machining_summary": {"num_operations": 2}, "operations": operations}
        z.writestr(directory + "featured_part_00017_operations.json", json.dumps(record))
    data.seek(0)
    return data


class GeometryTests(unittest.TestCase):
    def test_widen_before_products_and_respect_orientation(self):
        for shift in (0, -8192, 32768):
            for reverse in (False, True):
                with self.subTest(shift=shift, reverse=reverse):
                    mesh = mp.read_mesh(tetrahedron(7, shift, reverse))
                    self.assertEqual(mesh.volume, -7 if reverse else 7)
                    self.assertEqual(tuple(mesh.lo), (shift,) * 3)
                    self.assertEqual(tuple(mesh.hi), (shift + 7, shift + 2, shift + 3))

    def test_invalid_facet_data(self):
        good = tetrahedron(2)
        for data in (b"", bytes(84), good[:-1], good + b"x",
                     good[:80] + struct.pack(">I", 4) + good[84:],
                     tetrahedron(math.inf), tetrahedron(math.nan)):
            with self.subTest(length=len(data)), self.assertRaises(ValueError):
                mp.read_mesh(data)

    def test_signed_sequence_and_template_choice(self):
        part, = mp.read_parts(archive())
        self.assertEqual(part.number, 17)
        self.assertEqual(part.group, (1, 0, 1, 0, 0, 0, 0))
        self.assertEqual(part.split, mp.Split.TEST)
        first, second = part.steps
        self.assertEqual([first.given.subtype, second.given.subtype], [1, 3])
        self.assertIsInstance(first.given.kind, int)
        self.assertIsInstance(first.given.tool, int)
        self.assertNotEqual(first.given.tool, second.given.tool)
        self.assertEqual((first.given.prior, second.given.prior), (100, 80))
        self.assertEqual((first.change, second.change, second.reported), (20, -25, 25))
        self.assertFalse(first.outside)
        self.assertTrue(second.outside)
        self.assertTrue(second.inverted)
        self.assertEqual(second.excess, 5)

    def test_reject_invalid_joins_and_nonpositive_solids(self):
        for invalid in (archive(seq=2), archive(seq=True), archive(first=""),
                        archive(first="UNRECOGNIZED"), archive(middle=0), archive(last=-4)):
            with self.assertRaises(ValueError):
                mp.read_parts(invalid)

    def test_tolerances_only_affect_flags(self):
        step = mp.Step(mp.Input(1, 1, 1, 10, 10), 10.000001, 0, 0.01)
        self.assertFalse(step.inverted)
        self.assertFalse(step.outside)
        self.assertLess(step.change, 0)
        self.assertTrue(mp.Step(step.given, 10.1, 0.1, 0.011).outside)


def step(prior, delta, subtype=1, tool=1, blank=None):
    given = mp.Input(1, subtype, tool, prior if blank is None else blank, prior)
    return mp.Step(given, prior - delta, abs(delta), 0.0)


class BaselineTests(unittest.TestCase):
    def test_group_reordering_and_known_splits(self):
        rows = [step(100, 1, subtype) for subtype in (1, 1, 2, 2, 3, 4, 4)]
        for order in (rows, rows[::-1]):
            part = mp.Part(1, tuple(order))
            self.assertEqual(part.group, (2, 2, 1, 2, 0, 0, 0))
            self.assertEqual(part.split, mp.Split.TEST)
        self.assertEqual(mp.Part(2, (rows[2], rows[3])).split, mp.Split.VALIDATION)

    def test_scaled_medians_and_unseen_tool(self):
        train = [mp.Part(i, (step(volume, change, tool=i),))
                 for i, (volume, change) in enumerate([(100, 1), (4, 2), (50, 30)], 1)]
        fit = mp.fit(train)
        # Median fraction 0.5. Dividing medians would give 2/50.
        unknown = mp.Input(1, 1, 4, 40, 20)
        self.assertEqual(tuple(fit.predict(unknown)), (0, 2, 2, 2, 2, 20, 10))
        self.assertEqual(fit.predict(mp.Input(1, 1, 2, 60, 30)).prior, 15)
        self.assertEqual(fit.predict(mp.Input(1, 1, 3, 60, 30)).prior, 18)
        for invalid in [0, -2, math.inf, math.nan]:
            for blank, prior in [(invalid, 10), (10, invalid)]:
                with self.assertRaises(ValueError):
                    mp.Input(1, 1, 2, blank, prior)

    def test_fit_uses_distinct_training_denominators(self):
        fit = mp.fit([mp.Part(1, (step(100, 20), step(80, 40, blank=100)))])
        for tool in (1, 5):
            result = fit.predict(mp.Input(1, 1, tool, 200, 120))
            self.assertAlmostEqual(result.blank, 60)
            self.assertAlmostEqual(result.prior, 42)

    def test_fit_retains_signed_increases_and_even_median(self):
        parts = [mp.Part(1, (step(10, -5),)), mp.Part(2, (step(10, 1),))]
        result = mp.fit(parts).predict(mp.Input(1, 1, 1, 40, 20))
        self.assertEqual(tuple(result), (0, -2, -2, -2, -2, -8, -4))

    def test_held_out_outcome_can_change_only_later_inputs(self):
        train = [mp.Part(1, (step(100, 20),)), mp.Part(2, (step(100, 20, 3, 2),)),
                 mp.Part(3, (step(100, 20, 2),))]
        validation = mp.Part(4, (step(100, 90, 2), step(10, 2, 2, blank=100)))
        expected = mp.fit(train)
        traces = []
        for middle in (80, 70):
            test, = mp.read_parts(archive(middle, 50))
            fit = mp.fit([*train, validation, test])
            self.assertEqual(fit, expected)
            traces.append([fit.predict(s.given) for s in test.steps])
        self.assertEqual(traces[0][0], traces[1][0])
        self.assertEqual([t[1].prior for t in traces], [16, 14])
        self.assertEqual([t[1].blank for t in traces], [20, 20])

    def test_error_weights_and_fallback_count(self):
        model = mp.fit([mp.Part(1, (step(20, 4),))])
        result = mp.score(model, [mp.Part(2, (step(20, -4, tool=3),)),
                                  mp.Part(3, (step(100, 1), step(99, 7, blank=100)))])
        # Absolute errors for subtype and tool are 8, 3, 3.
        self.assertEqual(result.fallbacks, 1)
        self.assertAlmostEqual(result.mae[4], 14 / 3)
        self.assertEqual(result.median[4], 3)
        self.assertEqual(result.part_mae[4], 5.5)
        self.assertAlmostEqual(result.relative[4], (0.4 + 0.03 + 0.03) / 3)

    def test_paired_resampling_keeps_groups_intact_and_reweights_rows(self):
        fit = mp.fit([mp.Part(1, (step(20, 4),))])
        loss = (step(20, -1), step(21, -1, blank=20))
        scores = mp.score(fit, [mp.Part(2, (step(20, 4),)), mp.Part(3, loss), mp.Part(4, loss)])
        # One group improves by 4 on one row, one loses 4 on each of four rows.
        # Two group draws put probability 1/4 at each extreme.
        mean, lo, hi = mp.comparison(scores, 0, 4)
        self.assertAlmostEqual(mean, -2.4)
        self.assertEqual((lo, hi), (-4, 4))

    def test_report_distinguishes_growth_from_unsigned_source_field(self):
        parts = [mp.Part(1, (step(10, 1),)), mp.Part(2, (step(10, 1, 2),)),
                 mp.Part(3, (step(10, 1, 3),)),
                 mp.Part(4, (step(10, 1, 2), step(9, 1, 2, blank=10)))]
        text = mp.report([*parts, *mp.read_parts(archive())])
        self.assertIn("TEST\t1\t1\t2\t1\t1\t1\n", text)
        self.assertIn("largest growth\t17\t1\t-25.000000\t25.0000", text)

    def test_subtype_breakdown_keeps_growth_and_fallback(self):
        parts = [mp.Part(i, (step(10, 1, i),)) for i in (1, 2, 3)]
        parts.append(mp.Part(4, (step(10, 1, 2), step(9, 1, 2, blank=10))))
        first, = mp.read_parts(archive())
        second, = mp.read_parts(archive(80, 78))
        text = mp.report([*parts, first, mp.Part(18, second.steps)])
        # Subtype 3 changes by -25 and +2. Predictions are 1, 10 and 8.
        self.assertIn("3\t2\t13.50\t21.50\t19.50\n", text)
        self.assertIn("1\t2\t19.00\t10.00\t10.00\n", text)
