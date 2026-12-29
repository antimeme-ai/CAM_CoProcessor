from pathlib import Path
from tempfile import TemporaryDirectory
from unittest import TestCase
from unittest.mock import patch

from scripts.pockets import experiment as ex
from scripts.pockets.__main__ import main
from scripts.pockets.data import Exposure
from scripts.pockets.report import render, write
from tests.test_pocket_experiment import artificial


class Report(TestCase):
    def test_denominators_complete_and_summary_aligned_to_primary_column(self):
        study = ex.evaluate(*artificial(), Exposure.FULL, (11, 23), 2)
        with TemporaryDirectory() as td:
            out = Path(td)
            write([study], out)
            for name, size in (
                ("summary", 32),
                ("trials", 104),
                ("diagnostics", 16),
                ("contrasts", 12),
            ):
                rows = (out / (name + ".tsv")).read_text().splitlines()
                self.assertEqual(len(rows), size + 1)
                self.assertTrue(
                    all(len(r.split("\t")) == len(rows[0].split("\t")) for r in rows[1:])
                )
            header, *rows = [r.split("\t") for r in (out / "summary.tsv").read_text().splitlines()]
            joint = next(
                row
                for row in rows
                if row[header.index("rule")] == "JOINT" and row[header.index("common")] == "0"
            )
            self.assertAlmostEqual(
                float(joint[header.index("k08")]),
                study.cube(ex.Method.JOINT, False)[:, :, 7].mean(),
                places=7,
            )
            self.assertEqual(joint[header.index("trials")], "4")
            self.assertIn("JOINT", render(study))
            self.assertIn("104", render(study))

    def test_failures_have_rows_and_block_positive_reporting(self):
        with patch.object(ex.learner, "fit", side_effect=ValueError("invalid input")):
            study = ex.evaluate(*artificial(), Exposure.COARSE, (11,), 1)
        with TemporaryDirectory() as td:
            out = Path(td)
            write([study], out)
            summary = (out / "summary.tsv").read_text()
            self.assertIn("NA", summary)
            self.assertIn("40 failed", render(study))
            rows = (out / "trials.tsv").read_text().splitlines()
            self.assertEqual(len(rows), 65)
            self.assertEqual(sum("FAILED" in r for r in rows), 40)
            self.assertTrue(
                all("FAILED" in r for r in (out / "contrasts.tsv").read_text().splitlines()[1:])
            )

    def test_cli_development_never_aliases_a_full_run(self):
        small = ex.evaluate(*artificial(), Exposure.XYZ, (11,), 1)
        with (
            patch("scripts.pockets.__main__.load", return_value=artificial()) as get,
            patch("scripts.pockets.__main__.evaluate", return_value=small) as run,
            patch("builtins.print"),
        ):
            self.assertEqual(main(["--dev"]), 0)
            get.assert_called_once_with(True)
            self.assertEqual(run.call_count, 3)
