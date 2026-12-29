"""Independent cases for the two-piece replay exporter."""

import os
import tempfile
import unittest
from pathlib import Path

import numpy as np

from scripts import pairs


class Material(unittest.TestCase):
    def setUp(self):
        # Codes 2688 and 2017 from the overlap example, plus a two-site sweep.
        self.ends = np.zeros((685, 2), dtype=np.int16)
        self.ends[407] = 112
        self.ends[421] = 114
        self.ends[0] = [111, 113]

    def test_overlap_can_report_a_deeper_endpoint_than_the_requested_depth(self):
        for body, y, count in [(0, 3, 8), (4, 4, 8)]:
            old = np.zeros(225, dtype=np.uint8)
            first, reading = pairs.advance(self.ends, old, body, 2688)
            self.assertEqual(reading, 4)
            self.assertEqual(old.sum(), 0)
            last, reading = pairs.advance(self.ends, first, body, 2017)
            self.assertEqual(reading, y)
            if body == 4:
                self.assertEqual(np.count_nonzero(last == 3), count)
                self.assertEqual(np.count_nonzero(last == 4), 13)
                self.assertEqual(last.sum(), 76)
            self.assertEqual(first[112], 4)

    def test_zero_on_a_probe_is_a_reading(self):
        z = np.zeros(225, dtype=np.uint8)
        z, y = pairs.advance(self.ends, z, 2, 2003)
        self.assertEqual(y, 2)
        same, y = pairs.advance(self.ends, z, 2, 63)
        self.assertEqual(y, 0)
        np.testing.assert_array_equal(same, z)
        later, y = pairs.advance(self.ends, z, 2, 2688)
        self.assertEqual((y, later.sum()), (3, 15))

    def test_a_sweep_includes_the_middle_center_and_uses_one_minimum(self):
        z = np.zeros(225, dtype=np.uint8)
        z[112] = 9
        current, y = pairs.advance(self.ends, z, 0, 226 + 2 * 685)
        self.assertEqual(y, 3)
        self.assertEqual(np.count_nonzero(current), 11)
        self.assertEqual(current.sum(), 39)
        self.assertEqual(current[87], 3)
        for code in (-1, 0, 11186):
            with self.assertRaises(ValueError):
                pairs.advance(self.ends, z, 0, code)

    def test_changed_layout_and_unknown_data_fail_before_export(self):
        for raw in [b"CAMGRID0", b"CAMGRID1" + bytes(685 * 4 + 720 * 450)]:
            with self.assertRaises(ValueError):
                pairs.layout(raw)
        with tempfile.TemporaryDirectory() as d:
            root = Path(d)
            (root / "trees.tsv").write_text("1\t2\t3\n")
            with self.assertRaises(ValueError):
                pairs.source(root, "trees")


@unittest.skipUnless(
    os.environ.get("CAM_PAIR_RUN"), "set CAM_PAIR_RUN to full cam-life directory"
)
class Export(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        capture = pairs.read(
            Path(os.environ["CAM_PAIR_RUN"]), Path("target/release/cam-life")
        )
        cls.source = capture
        cls.data = pairs.compile_study(capture)

    def test_reject_the_wrong_strategys_tree_even_at_identical_totals(self):
        data = self.data
        ix = (1007 - 901, 1465 - 901)
        value = int(data.mapping[ix])
        self.assertEqual(value >> 1, 9)
        try:
            data.mapping[ix] = value & 1
            with self.assertRaises(ValueError):
                pairs.verify_refs(self.source, data)
        finally:
            data.mapping[ix] = value

    def test_reject_same_scores_and_readings_on_the_wrong_cells(self):
        data = self.data
        trace = data.rows[data.first[0, data.fixed[0, 0], 1]]
        np.testing.assert_array_equal(trace[:4], [2003, 2688, 2, 3])
        np.testing.assert_array_equal(trace[10:], [83, 98])
        for shift in ([1095, 1128], [0, 0], [83, len(data.grids)]):
            try:
                trace[10:] = shift
                with self.assertRaisesRegex(ValueError, "stock"):
                    pairs.verify_refs(self.source, data)
            finally:
                trace[10:] = [83, 98]
        try:
            data.grids[[83, 1095]] = data.grids[[1095, 83]]
            with self.assertRaisesRegex(ValueError, "stock"):
                pairs.verify_refs(self.source, data)
        finally:
            data.grids[[83, 1095]] = data.grids[[1095, 83]]

    def test_reintroduced_bodies_must_have_a_trace(self):
        data = self.data
        ix = (912 - 901, pairs.MASKS.index(15), 2)
        ident = int(data.second[ix])
        np.testing.assert_array_equal(data.rows[ident, :6], [2603, 4053, 2, 4, 12, 4])
        try:
            data.second[ix] = 0
            with self.assertRaises(ValueError):
                pairs.verify_refs(self.source, data)
        finally:
            data.second[ix] = ident

    def test_no_forced_completion_and_wide_material_counts(self):
        data = self.data

        def row(a, b, body):
            tree = int(data.mapping[a - 901, b - 901]) >> 1
            return data.rows[data.first[a - 901, tree, body - 1]]

        v = row(1077, 1465, 5)
        self.assertEqual(tuple(v[6:10]), (0, 1, 0, 517))
        v = row(917, 905, 5)
        self.assertEqual(tuple(v[:10]), (2688, 2017, 4, 4, 17, 16, 0, 0, 3, 69))
        v = data.rows[data.first[4, data.fixed[4, 0], 0]]
        self.assertEqual(tuple(v[:9]), (2003, 0, 3, 0, 17, 17, 0, 0, 21))

    def test_branch_and_survey_damage_rejected(self):
        src = self.source
        for column in (3, 4, 5, 12, 14, 16):
            raw = src.first[0, 0, 1]
            raw[column] += 1
            try:
                with self.assertRaises(ValueError):
                    pairs.compile_study(src)
            finally:
                raw[column] -= 1
