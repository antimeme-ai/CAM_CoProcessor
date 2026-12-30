"""Keep proposal assessment and paid consequences separate on the old examples."""

import os
import unittest
from pathlib import Path
from tempfile import TemporaryDirectory

import numpy as np
from numpy.testing import assert_array_equal as same

from scripts.marks import calibration, contact, fidelity, intervene, reach
from scripts.marks.diagnose import Study, Task, affected, evaluate, write
from scripts.marks.forecast import Answer, Questions
from scripts.marks.grids import make
from scripts.marks.train import Deployment
from scripts.marks.value import BASE, matrix_scores

try:
    from scripts.marks import neural
except ModuleNotFoundError as e:
    if e.name != "torch":
        raise
    neural = None


@unittest.skipUnless(
    Path(os.getenv("CAM_MARKS", "target/release/cam-marks")).exists(), "build cam-marks"
)
class Test(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        b = make().take([2, 3, 4])
        q = Questions(b.grid)
        cls.direct = calibration.load(BASE / "marks/calibration")
        short = calibration.load(BASE / "marks/calibration", True)
        t, u = contact.calibrated(q.bits, cls.direct)
        truth = intervene.decide(q, t, u)
        exposure = reach.weights(t, u, q.caps, q.needs, q.index)
        novel = fidelity.contrasts(q.bits, q.bits)
        j = np.array(
            [
                [5076, 5015, 4906, 2378, 3386, 5076, 4913],
                [5363, 5276, 5450, 4273, 4595, 5402, 5365],
                [5076, 5015, 4906, 2378, 3386, 5076, 4913],
            ]
        )
        cls.s = Study(b, q, truth, j, exposure, novel, cls.direct, short)

    def test_binding_and_parallel_report(self):
        from scripts.marks.diagnose import process, verify_jobs

        s = self.s
        raw = s.truth.plans.count
        a = Answer(matrix_scores(raw), raw, 1, s.truth.t, s.truth.u)
        with TemporaryDirectory() as td:
            out = Path(td) / "test"
            process(s, [Task(11, a, None), Task(12, a, None)], out, workers=2)
            verify_jobs(out, s.batch.ids, s.j)
            with self.assertRaises(ValueError):
                verify_jobs(out, s.batch.ids[::-1], s.j)
            wrong = s.j.copy()
            wrong[1, 3] += 1
            with self.assertRaises(ValueError):
                verify_jobs(out, s.batch.ids, wrong)
            with np.load(out / "decisions.npz", allow_pickle=False) as stored:
                same(stored["arr_1"], [[11, 0], [11, 9], [11, 10], [12, 0]])

    def test_exchange_identity_and_class(self):
        from scripts.marks.diagnose import Output, _record
        from scripts.marks.intervene import Mode, Variant

        s = self.s
        t = s.truth.t
        u = np.full_like(s.truth.u, 16)
        free = intervene.decide(s.q, t, u, s.truth)
        fixed = np.broadcast_to(np.arange(112), t.shape[:-1])
        rotate = (fixed + 16) % 112
        wrong = t.copy()
        wrong[0, 0, 0, 0] = 1
        for variant in (
            Variant(Mode.EQUAL, t, u, rotate),
            Variant(Mode.ROTATE, t, u, fixed),
            Variant(Mode.EQUAL, t, u, fixed),
            Variant(Mode.ROTATE, t, u),
            Variant(Mode.REPAIR, t, u, rotate),
            Variant(Mode.ROTATE, wrong, u, rotate),
        ):
            with self.assertRaises(ValueError):
                _record(Output(111), s, variant, free, free)
        _record(Output(111), s, Variant(Mode.ROTATE, t, u, rotate), free, free)

    def test_payment_for_an_unselected_message(self):
        from types import SimpleNamespace

        from scripts.marks.diagnose import load_j
        from scripts.marks.score import _all_prices

        s = self.s
        paid = np.zeros((3, 7, 14), int)
        paid[:, :, 0] = s.j // 2
        paid[:, :, 6] = s.j - paid[:, :, 0]
        with TemporaryDirectory() as td:
            out = Path(td)
            _all_prices(SimpleNamespace(batch=s.batch, j=s.j, paid=paid), out, s.j, s.j)
            same(load_j(out, s.batch.ids), s.j)
            path = out / "values.tsv"
            raw = path.read_text().splitlines()
            row = raw[3].split()
            for col in (2, 11):
                row[col] = str(int(row[col]) + 200)
            raw[3] = "\t".join(row)
            path.write_text("\n".join(raw) + "\n")
            with self.assertRaisesRegex(ValueError, "work"):
                load_j(out, s.batch.ids)

    def test_records_and_erasures(self):
        t, u = self.s.truth.t, self.s.truth.u
        raw = self.s.truth.plans.count
        a = Answer(matrix_scores(raw), raw, 1, t, u)
        result = evaluate(self.s, Task(11, a, None))
        with TemporaryDirectory() as td:
            out = Path(td) / "test"
            write(out, [result], self.s)

            def read(stem):
                return np.genfromtxt(
                    out / f"{stem}.tsv", names=True, dtype=None, encoding="ascii"
                )

            d = read("changes")
            d = d[(d["weight"] == 0) & (d["group"] == -1)]
            same(d["mode"], [0, 9, 10])
            same(d["earned"], 3 * [5076 * 2 + 5450])
            self.assertFalse(d["wrong"].any())
            self.assertFalse(d["switched"].any())
            a = read("prior")
            self.assertEqual(len(a), 63)
            same(a["replayed"], a["predicted"])
            b = read("last")
            self.assertEqual(b["n"][0], 100352)
            self.assertFalse(b["error"].any())
            c = read("permission")
            self.assertEqual(len(c), 10)
            self.assertFalse(c["survivor"].any())
            with np.load(out / "decisions.npz", allow_pickle=False) as stored:
                same(stored["arr_0"], self.s.batch.ids)
                same(stored["arr_1"], [[11, 0], [11, 9], [11, 10]])
                same(stored["arr_2"], np.tile([0, 2, 0], (3, 1)))
                same(stored["arr_3"], np.tile(raw[None], (3, 1, 1)))

    def test_holes_are_counted_only_after_a_live_prefix(self):
        q, truth = self.s.q, self.s.truth
        u = truth.u.copy()
        u[0, 0, 15, 0] = 255
        data = affected(q, truth.t, u)
        self.assertEqual(data.sum(), 0)
        u[0, 0, 0, 0] = 255
        data = affected(q, truth.t, u)
        self.assertEqual(int(data[:, 0].sum()), 3)
        self.assertEqual(data.shape, (3, 21))
        self.assertEqual(data.sum(), 9)  # masks 1,17,255 for body 1
        self.assertFalse(data[:, 1].any())

    @unittest.skipUnless(neural is not None, "optional torch")
    def test_all_interventions(self):
        from scripts.marks.forecast import learned

        q = self.s.q
        with TemporaryDirectory() as td:
            out = Path(td) / "test"
            model = neural.Dynamics(1, neural.Encoder(11), 11)
            entry = Deployment(1, 1, 11, 1, 1, 0, 6, Path(td) / "111.npz")
            neural.save(entry.path, model)
            a = learned(model, q, 1)
            result = evaluate(self.s, Task(111, a, entry))
            write(out, [result], self.s)
            x = np.genfromtxt(
                out / "swaps.tsv", names=True, dtype=None, encoding="ascii"
            )
            same(np.unique(x["mode"]), [6, 7])
            self.assertEqual(len(x), 12)
            y = np.genfromtxt(
                out / "donors.tsv", names=True, dtype=None, encoding="ascii"
            )
            self.assertEqual(len(y), 216)
            same(np.unique(y["mode"]), [6, 7])
            self.assertEqual(y["n"][(y["mode"] == 7) & (y["different"] == 1)].sum(), 0)
            with np.load(out / "decisions.npz", allow_pickle=False) as stored:
                same(stored["arr_1"][:, 1], np.arange(9))
                same(stored["arr_2"][0], a.codes)
                same(stored["arr_3"][0], a.counts)
                same(stored["arr_3"][0], stored["arr_3"][8])
            neural.save(entry.path, neural.Dynamics(1, neural.Encoder(23), 23))
            with self.assertRaises(ValueError):
                evaluate(self.s, Task(111, a, entry))
