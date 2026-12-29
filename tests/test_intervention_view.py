"""A generated inspection must preserve accepted evidence and its boundaries."""

import unittest
from html.parser import HTMLParser
from pathlib import Path
from tempfile import TemporaryDirectory
from types import SimpleNamespace

import numpy as np

from scripts.interventions import view
from scripts.interventions.metrics import assess


class Markup(HTMLParser):
    def __init__(self, source):
        super().__init__()
        self.records = []
        self.feed(source)
        self.close()

    def handle_starttag(self, tag, attrs):
        self.records.append(dict(attrs))

    def fields(self, name):
        return [r[name] for r in self.records if name in r]


def fixture():
    # A two-body reader fixture. The scene and winner checks belong to the
    # native replay and selection layers. Here the two idealized probes exercise
    # the display of zero, absent readings, free stop and a reversed order.
    grid = np.zeros(225, np.uint8)
    grid[0] = 2
    before = np.zeros((2, 225), np.uint8)
    before[1, 0] = 1
    surfaces = np.broadcast_to(before[None, :, None, :], (3, 2, 2, 225))
    masks = np.full((3, 2, 2), 17, np.uint8)
    masks[1, 0] = 1
    masks[1, 1] = 16
    info = np.array([[1, 0, 0, 1, 2], [2, 0, 0, 0, 2]], np.uint32)
    rows = np.zeros((3, 16), np.uint32)
    rows[:, 2] = 3
    rows[1:, 3] = 2
    rows[1:, 5] = 2
    rows[1, 6:8] = 2, 490
    rows[2, 6:8] = 1, 671
    rows[1:, 8] = 1
    rows[1:, 12] = (2, 1)
    learned = np.tile([1, 2, 0, 0], (35, 1))
    learned[15] = [2, 1, 0, 0]
    state = SimpleNamespace(
        codes=np.array([0, 1, 2]), lower=grid, upper=grid,
        initial=before, outcomes=rows, surfaces=surfaces, masks=masks,
    )
    case = SimpleNamespace(
        key=(941, 1, 17), reasons=3, info=info, outcomes=rows[1:],
        scores=np.array([[1.25, 0.1], [-0.5, 0.2], [0.125, -0.75]]),
        assessment=assess(2, 1, info, 0, 0, (3, 0), rows[1:, :8], learned),
    )
    return SimpleNamespace(cases=(case,), counts=(63, 3, 8), promote=False), [state]


class Presentation(unittest.TestCase):
    def test_ranges_are_over_whole_surfaces(self):
        # The two viable estimates of this piece both lack one unit and
        # remove two optional units. Neither cellwise extreme is possible.
        lo = np.array([1, 1, 0, 0], np.uint8)
        surfaces = np.array([[0, 1, 0, 2], [1, 0, 2, 0], [3, 3, 0, 0]], np.uint8)
        frames = view.frames(lo, surfaces, [1, 16, 32], [17, 17, 32])
        for frame in frames[:2]:
            self.assertEqual(frame.totals, (1, 2, 1, 1, 2, 2))
            self.assertEqual(tuple(frame.low), (0, 0, 0, 0))
            self.assertEqual(tuple(frame.high), (1, 1, 2, 2))
            self.assertEqual(frame.mask, 17)
        self.assertEqual(frames[2].totals, (0, 4, 0, 0, 4, 4))
        self.assertEqual(tuple(frames[2].low), (3, 3, 0, 0))

    def test_numeric_fields_keep_models_order_and_free_stop(self):
        collection, scenes = fixture()
        source = view.document(collection, scenes)
        doc = Markup(source)
        self.assertEqual(doc.fields("data-key"), ["941 1 17 3"])
        self.assertEqual(doc.fields("data-counts"), ["63 3 8"])
        self.assertEqual(doc.fields("data-order")[3:6], ["1 2", "2 1", "1 2"])
        self.assertEqual(len(doc.fields("data-choice")), 21)
        # Rule index, width index, winning code and ten assessment entries.
        self.assertIn("5 1 0 0 0 3 0 0 0 3 1161 1 2", doc.fields("data-choice"))
        self.assertEqual(doc.fields("data-scores"), ["1.25 -0.5 0.125", "0.1 0.2 -0.75"])
        self.assertIn("1 0 0 0 0", doc.fields("data-route"))
        self.assertIn("5 1 0 0 0", doc.fields("data-route"))
        self.assertIn("5 -1 0 0 0", doc.fields("data-route"))
        self.assertFalse(doc.fields("src") or doc.fields("href"))
        self.assertEqual(view.document(collection, scenes), source)

    def test_refuse_nonfinite_score_and_substituted_case_count(self):
        collection, scenes = fixture()
        with self.assertRaises(ValueError):
            view.document(collection, [])
        collection.cases[0].scores[0, 0] = np.inf
        with self.assertRaises(ValueError):
            view.document(collection, scenes)

    def test_only_a_new_html_file_outside_the_run(self):
        with TemporaryDirectory() as tmp:
            root = Path(tmp)
            run = root / "example"
            run.mkdir()
            (root / "alias").symlink_to(run, target_is_directory=True)
            data = run / "evidence.bin"
            data.write_bytes(b"untouched")
            symlink = root / "redirect.html"
            symlink.symlink_to(data)
            other = root / "previous.html"
            other.hardlink_to(data)
            for path in (run / "x.html", root / "alias/other.html", data,
                         root / "other.bin", symlink, other):
                with self.subTest(path=path), self.assertRaises((ValueError, OSError)):
                    view.write(run, path, "changed")
            self.assertEqual(data.read_bytes(), b"untouched")
            self.assertEqual(list(run.iterdir()), [data])
            new = root / "public" / "test.html"
            view.write(run, new, "new")
            with self.assertRaises(FileExistsError):
                view.write(run, new, "newer")
            self.assertEqual(new.read_text(), "new")
