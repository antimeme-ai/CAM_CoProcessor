"""Numerical exports permit independent checks with a standard TSV reader."""

import csv
import gzip
import os
import unittest
from contextlib import ExitStack
from pathlib import Path
from tempfile import TemporaryDirectory

import numpy as np

from scripts.campaign import compare, evaluate, registry, sealed, statistics, tables


def read(folder, name):
    path = folder / name
    opener = gzip.open if name.endswith(".gz") else open
    with opener(path, "rt", encoding="ascii", newline="") as src:
        reader = csv.reader(src, delimiter="\t")
        header = next(reader)
        if len(set(header)) != len(header):
            raise ValueError(f"duplicate fields in {name}")
        rows = list(reader)
        if not rows or any(len(row) != len(header) for row in rows):
            raise ValueError(f"missing rows in {name}")
        return header, rows


class Tab(unittest.TestCase):
    def test_exact_numerators_round_trip_no_internal_strings(self):
        with TemporaryDirectory() as d:
            root = Path(d)
            for name in ("b.tsv", "c.tsv.gz", "d.tsv.gz"):
                with ExitStack() as stack:
                    write = tables.table(stack, root / name, "one two three four")
                    write(np.int64(13), 2**80 + 1, 1.012345678901, np.nan)
                    for args in [(1,), (1, 2, 3, np.inf), (1, 2, 3, "x")]:
                        with self.assertRaises((ValueError, TypeError)):
                            write(*args)
                header, (row,) = read(root, name)
                self.assertEqual(header, ["one", "two", "three", "four"])
                self.assertEqual(int(row[0]), 13)
                self.assertEqual(int(row[1]), 2**80 + 1)
                self.assertAlmostEqual(float(row[2]), 1.012345678901, places=11)
                self.assertEqual(row[3], "nan")
            self.assertEqual(
                (root / "c.tsv.gz").read_bytes(), (root / "d.tsv.gz").read_bytes()
            )
            with ExitStack() as stack, self.assertRaises(FileExistsError):
                tables.table(stack, root / "b.tsv", "x")


EXAMPLE = os.environ.get("CAM_CAMPAIGN_SMALL")


@unittest.skipUnless(EXAMPLE, "specify the small release")
class Records(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        p = Path(EXAMPLE)
        ledger = sealed.Ledger.open(p / "issued", 2)
        data = evaluate.validated(p / "bills", ledger)
        c = statistics.gather(data, 0, 512)
        cls.c = c
        temp = TemporaryDirectory()
        cls.addClassCleanup(temp.cleanup)
        cls.root = Path(temp.name)
        with ExitStack() as stack:
            t = tables.Tables(stack, cls.root)
            t.acquired(c)
            t.prices(c, 0)
            a = compare.assess(c, 13, 0)
            t.condition(c, a)
        cls.a = a

    @classmethod
    def data(cls, name):
        return list(csv_records(cls.root, name))

    def test_scores_all_controls_and_undefined_predictions(self):
        methods = self.c.methods
        for name in ("net", "work", "tasks.tsv.gz", "price"):
            rows = self.data(name)
            self.assertEqual(len(rows), 109)
            for m, row in zip(methods, rows, strict=True):
                self.assertEqual(int(row["method"]), m.key)
                self.assertEqual(int(row["family"]), 0)
                self.assertEqual(int(row["budget"]), 512)
                self.assertEqual(int(row["redraw"]), 0)
        rows = self.data("work")
        self.assertEqual(rows[1]["marginal_error"], "nan")
        j = methods.index(registry.PRIMARY)
        self.assertGreater(float(rows[j]["pair_error"]), 0.0)
        self.assertAlmostEqual(float(rows[j]["net"]), self.a.mean[j])
        tasks = self.data("tasks.tsv.gz")
        for i, row in enumerate(tasks):
            self.assertEqual(int(row["cash"]), self.a.panel.cash[0, i])
            self.assertEqual(int(row["den"]), self.a.panel.den)
            self.assertEqual(2 * int(row["points_den"]), int(row["den"]))
            physical = self.c.sheet.value[
                0, 0, 0, sealed.where(512, methods[i]), 2
            ].mean()
            self.assertAlmostEqual(
                int(row["points_num"]) / int(row["points_den"]), physical
            )

            self.assertEqual(int(row["initial"]), self.a.panel.initial[0, i])
            self.assertEqual(int(row["first"]), self.a.bill.times[0, i])
            self.assertEqual(int(row["task"]), 0)
        for row in self.data("net"):
            self.assertAlmostEqual(
                float(row["delta_productive"]), float(row["net"]) - self.a.mean[1]
            )
            self.assertAlmostEqual(
                float(row["vs_method"]), self.a.mean[j] - float(row["net"])
            )
            self.assertEqual(
                int(row["primary_wins"])
                + int(row["primary_ties"])
                + int(row["primary_losses"]),
                1,
            )
        direct = self.data("price")[0]
        self.assertEqual(float(direct["fee_change"]), -2)
        self.assertEqual(float(direct["adapt7"]), 0)

    def test_payback_and_action_changes(self):
        rows = self.data("recovery")
        self.assertEqual(len(rows), 109 + 21)
        for row in rows[:109]:
            self.assertEqual(int(row["reference"]), 101)
            i = int(row["now"]) + int(row["later"]) + int(row["never"])
            self.assertEqual(i, 1)
        self.assertTrue(all(int(t["reference"]) % 100 == 21 for t in rows[109:]))
        self.assertEqual(len(self.data("horizons")), 4 * len(rows))
        changed = self.data("changes")
        self.assertEqual(len(changed), len(self.a.variants.methods))
        for t, k in zip(changed, self.a.variants.methods, strict=True):
            ids = sealed.where(512, self.c.methods[k])
            active = self.c.sheet.change[0, 0, 0, ids, 0]
            self.assertEqual(int(t["active"]), active.sum())
            self.assertEqual(int(t["cases"]), len(ids))
            self.assertAlmostEqual(
                float(t["first_mass"]), self.c.sheet.change[0, 0, 0, ids, 4].mean()
            )

    def test_training_schedules_hold_counts_per_task_and_campaign(self):
        c = self.c
        data = self.data("acquisition")
        self.assertEqual(len(data), 6)
        for k, r in enumerate(data):
            self.assertEqual(int(r["rule"]), k)
            self.assertEqual(int(r["campaigns"]), 512)
            self.assertEqual(int(r["points"]), c.sheet.totals[0, k, 2])
            self.assertEqual(int(r["half"]), c.sheet.totals[0, k, 0])
        events = self.data("triggers")
        self.assertEqual(len(events), 6 * 2 * 28)
        detailed = [x for x in events if int(x["triple"]) != 0]
        total = [x for x in events if int(x["triple"]) == 0]
        self.assertEqual(sum(int(x["eligible"]) for x in total), (56 + 50) * 6)
        self.assertEqual(sum(int(x["eligible"]) for x in detailed), (56 + 50) * 6)
        bought = sum(int(x["purchases"]) for x in total)
        self.assertEqual(bought, c.sheet.triples[0, ..., 1:].sum())
        for row in events:
            self.assertEqual(int(row["zero_logs"]), int(int(row["purchases"]) == 0))
            self.assertEqual(int(row["zero_tasks"]), int(row["zero_logs"]))

    def test_fitting_and_prediction_diagnostics(self):
        spectra = self.data("spectra.tsv.gz")
        self.assertEqual(len(spectra), 8)
        self.assertEqual(
            [int(x["rank"]) for x in spectra], [7, 14, 20, 20, 0, 14, 20, 20]
        )
        self.assertEqual(len(self.data("products")), 350)
        row = next(
            x
            for x in self.data("products")
            if x["method"] == "2641" and x["power0"] == "3" and x["power2"] == "1"
        )
        self.assertEqual(int(row["eligible"]), 56)
        self.assertEqual(int(row["zero"]), 1)
        self.assertAlmostEqual(float(row["primitive"]), 0.00279907)
        self.assertAlmostEqual(float(row["target"]), 0.01413917)
        j = self.c.methods.index(registry.PRIMARY)
        diag = self.data("fits")[j]
        self.assertAlmostEqual(
            float(diag["gap"]), float(diag["training_error"]) - float(diag["tail"])
        )
        self.assertGreater(float(diag["non_psd"]), 0)
        self.assertEqual(int(diag["starts"]), 3)
        self.assertEqual(int(diag["failed"]), 0)


def csv_records(root, name):
    header, rows = read(root, name if name.endswith(".gz") else name + ".tsv")
    for row in rows:
        yield dict(zip(header, row, strict=True))
