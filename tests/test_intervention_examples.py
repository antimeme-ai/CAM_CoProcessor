"""Small, invented observer records. Exercise the retained files without fitting."""

import math
import unittest
from pathlib import Path
from tempfile import TemporaryDirectory
from unittest.mock import patch

import numpy as np

from scripts.interventions import examples
from scripts.interventions.driver import MODELS
from scripts.interventions.learner import Arm
from scripts.interventions.streams import Audit, Public

_DIAGNOSTICS = (
    "method name seed failed steps bottleneck_variance bottleneck_rank target_variance "
    "target_rank auxiliary_mse shuffle_identity shuffle_equal primary_mse extra_mse"
)
_GATE = ("complete primary_trials strict_against_all common_seeds common_families "
         "failed_models replay_errors promote")
_FIXED = ((1146, 0, 255), (1164, 0, 255), (941, 1, 17), (942, 1, 17), (1461, 3, 1))


def _student(root, number, sign, bias):
    # A single active path from u[0] to the output, or just the bias.
    weights = np.zeros(789, "<f8")
    weights[156 + 12 * 24] = weights[684] = 1.
    weights[784], weights[-1] = sign, bias
    (root / "models" / f"{number}.bin").write_bytes(b"CAMNET01" + weights.tobytes())


class Examples(unittest.TestCase):
    def setUp(self):
        tmp = TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.root = Path(tmp.name)
        self.arrays = self.root / "arrays"
        self.tables = self.root / "tables"
        for directory in (self.arrays, self.tables, self.root / "models"):
            directory.mkdir()
        # The stream parser has its own binary fixtures. Here the retained
        # model, proposals, scores, diagnostic and gate files are real.
        self.keys = np.array(sorted((*_FIXED, (901, 0, 255), (951, 0, 255),
                                     (956, 0, 255), (1326, 2, 204))), dtype=np.uint32)
        s = len(self.keys)
        size = np.array([int(mask).bit_count() for mask in self.keys[:, 2]])
        lengths = [3 if h == 3 else 5 for _, h, _ in self.keys]
        offsets = np.cumsum([0, *lengths])
        m = offsets[-1]
        x = np.zeros((s, 12))
        x[:, 4] = .5
        u = np.zeros((m, 9))
        info = np.zeros((m, 5), np.uint32)
        self.proposals = np.zeros((35, s, 4), np.uint32)
        outcomes = np.zeros((m, 16), np.uint32)
        meta = np.zeros((s, 7), np.uint32)
        self.live = np.zeros((s, 25), np.uint32)
        self.full = self.live.copy()
        for i, (g, h, mask) in enumerate(self.keys):
            a, b = offsets[i:i + 2]
            n, count = size[i], b - a
            codes = list(range(226, 226 + count))
            info[a:b, 0] = codes
            info[a:b, 1] = np.arange(1, count + 1)
            info[a:b, 4] = n
            u[a:b, 0] = np.arange(count) / 8
            rows = outcomes[a:b]
            if g in (901, 1461):
                rows[0, :2] = 1
            if g in (941, 956):
                rows[-1, :2] = 1
            if g == 951:
                rows[2, :2] = 1
            rows[:, 2] = n * 8 - np.arange(1, count + 1)
            rows[:, 3] = n
            rows[:, 6:8] = (1, 225)
            meta[i, 0] = n * 8
            for j, (arm, seed) in enumerate(MODELS):
                order = codes[::-1] if arm == Arm.DIRECT and seed == 11 else codes
                if arm == Arm.DIRECT and seed == 37 and g in (951, 956):
                    order = [228, 229, 226, 227]
                if arm == Arm.RAW and seed == 23:
                    order = codes[::-1]
                self.proposals[j, i, :min(count, 4)] = order[:4]
            for records, take in ((self.live, 2), (self.full, count)):
                k = max(range(take), key=lambda j: (int(rows[j, 0]), j))
                pair = codes[:2] if records is self.live else [0, 0]
                records[i] = [g, h, mask, count, *pair, codes[k], take, 225 * take, *rows[k]]

        self.offer = Public(self.keys, x, offsets, info, u)
        self.audit = Audit(meta, outcomes)
        self.sources = (None, None, self.offer, (self.offer, self.audit), self.live, self.full)
        np.save(self.arrays / "proposals.npy", self.proposals, allow_pickle=False)
        self.gate = self.tables / "gate.tsv"
        self.gate.write_text(_GATE.replace(" ", "\t") + "\n" +
                             f"1\t{sum(size[:-1])}\t0\t0\t0\t0\t0\t0\n")
        self.diag = self.tables / "diagnostics.tsv"
        lines = [_DIAGNOSTICS.replace(" ", "\t")]
        for arm, seed in MODELS:
            num = int(arm) * 100 + seed
            metrics = ["", ""] if arm == Arm.RANKING else ["0", "0"]
            if num in (1111, 1311, 1411, 1423):
                sign, bias = {1111: (1, 0.), 1311: (-1, 1.25),
                              1411: (0, 1 / 512), 1423: (1, -.25)}[num]
                _student(self.root, num, sign, bias)
                # Match the hidden layer's SIMD layout even when tanh has
                # a separate implementation for strided inputs.
                scores = sign * np.tanh(np.repeat(u[:, :1], 24, axis=1))[:, 0] + bias
                np.save(self.arrays / f"{num}.npy", scores, allow_pickle=False)
                errors = [sum((scores[j] - outcomes[j, 0] / n)**2 for j in range(a, b)) / (b - a)
                          for n, a, b in zip(size, offsets, offsets[1:])]
                metrics = [f"{np.average(errors[:-1], weights=size[:-1]):.10g}", f"{errors[-1]:.10g}"]
            aux = ["1", "3", ".25"] if arm >= Arm.JOINT else [""] * 3
            rates = ["0", "0"] if arm == Arm.SHUFFLED else ["", ""]
            lines.append("\t".join(map(str, (int(arm), arm.name, seed, 0, 2400, 1, 2,
                                               *aux, *rates, *metrics))))
        self.diag.write_text("\n".join(lines) + "\n")

    def select(self):
        def read(path, mode, fold):
            self.assertEqual(fold, 3)
            self.assertEqual(path.parent, self.arrays)
            self.assertEqual(path.name, ("", "", "offer.bin", "audit.bin", "play.bin", "full.bin")[mode])
            return self.sources[mode]
        with patch.object(examples, "read", side_effect=read):
            return examples.select(self.root)

    def test_strict_primary_scan_fixed_order_overlap_and_control(self):
        before = [(p, p.read_bytes()) for p in self.root.rglob("*") if p.is_file()]
        group = self.select()
        self.assertIsInstance(group, examples.Collection)
        self.assertIs(group.promote, False)
        self.assertEqual(group.counts, (2, 1, 2))
        self.assertEqual(tuple(c.key for c in group.cases), (*_FIXED, (901, 0, 255)))
        self.assertEqual([c.reasons for c in group.cases], [1, 1, 11, 1, 1, 4])
        c = group.cases[0]
        self.assertIsInstance(c, examples.Case)
        self.assertEqual(c.stop, (64, 0))
        self.assertEqual(c.info.shape, (5, 5))
        self.assertEqual(c.outcomes.shape, (5, 16))
        self.assertEqual(c.scores.shape, (3, 5))
        np.testing.assert_array_equal(c.scores[:, 0], [0., 1 / 512, 1.25])
        self.assertEqual(c.assessment.proposals.shape, (43, 4))
        np.testing.assert_array_equal(c.assessment.proposals[8], [230, 229, 228, 227])
        np.testing.assert_array_equal(c.assessment.proposals[18], [226, 227, 228, 229])
        # Tied declaration headline, different physical winners.
        np.testing.assert_array_equal(c.assessment.winners[1, [8, 18]], [230, 227])
        np.testing.assert_array_equal(c.assessment.values[1, [8, 18], 0], [0, 0])
        np.testing.assert_array_equal(c.assessment.values[1, 18, 6:8], [2, 450])
        np.testing.assert_array_equal(group.cases[4].assessment.proposals[8], [228, 227, 226, 0])
        for path, data in before:
            self.assertEqual(path.read_bytes(), data)

    def test_no_matches_retains_only_fixed_states(self):
        labels = np.zeros((len(self.keys), 45))
        labels[-1, 18] = 1  # A paid ring control cannot supply a primary example.
        selected, counts = examples._pick(self.keys, labels)
        self.assertEqual(counts, (0, 0, 0))
        self.assertEqual([tuple(self.keys[i]) for i in selected], list(_FIXED))
        self.assertEqual(list(selected.values()), [1] * 5)

    def test_paired_substitution_preserves_totals_and_first_matches(self):
        # Transfer a Direct-only success from 956 to 951. The first loss
        # remains at 941 and neither substituted state is displayed.
        altered = self.proposals.copy()
        for goal in (951, 956):
            i = np.flatnonzero(self.keys[:, 0] == goal)[0]
            altered[0, i] = altered[2, i]
        np.save(self.arrays / "proposals.npy", altered, allow_pickle=False)
        with self.assertRaisesRegex(ValueError, "proposal|prefix"):
            self.select()

    def test_swapping_raw_student_scores_and_proposals_together(self):
        for folder, ext in ((self.root / "models", "bin"), (self.arrays, "npy")):
            first, other = (folder / f"{k}.{ext}" for k in (1411, 1423))
            a, b = first.read_bytes(), other.read_bytes()
            first.write_bytes(b)
            other.write_bytes(a)
        self.proposals[[15, 16]] = self.proposals[[16, 15]]
        np.save(self.arrays / "proposals.npy", self.proposals, allow_pickle=False)
        with self.assertRaisesRegex(ValueError, "diagnostic|MSE|error"):
            self.select()

    def test_score_precision_on_the_paid_ring_control(self):
        path = self.arrays / "1411.npy"
        saved = np.load(path, allow_pickle=False)
        # One raw change keeps the key, the other leaves the half-key tie.
        for value in (math.nextafter(1 / 512, 0.), math.nextafter(1 / 512, 1.), np.inf):
            altered = saved.copy()
            altered[-1] = value
            np.save(path, altered, allow_pickle=False)
            with self.subTest(value=value), self.assertRaises(ValueError):
                self.select()

    def test_proposal_shape_dtype_control_padding_and_fallback(self):
        a = self.proposals.copy()
        b = self.proposals.copy()
        a[34, -1] = 0
        b[0, -1, -1] = 229
        for bad in (a, b, self.proposals[:-1], self.proposals.astype(float)):
            np.save(self.arrays / "proposals.npy", bad, allow_pickle=False)
            with self.subTest(shape=bad.shape, dtype=bad.dtype), self.assertRaises(ValueError):
                self.select()

    def test_gate_and_diagnostic_identity(self):
        for path, changes in (
            (self.gate, ((0, "0"), (1, "17280"), (2, "1"), (3, "4"), (4, "3"),
                         (5, "1"), (6, "1"), (7, "1"))),
            (self.diag, ((0, "12"), (1, "JOINT"), (2, "23"), (3, "1"), (4, "2399"),
                         (12, "0.5"), (13, "0.5"))),
        ):
            old = path.read_text()
            lines = old.splitlines()
            for col, value in changes:
                row = lines[1].split("\t")
                row[col] = value
                path.write_text("\n".join([lines[0], "\t".join(row), *lines[2:]]) + "\n")
                with self.subTest(path=path.name, col=col), self.assertRaises(ValueError):
                    self.select()
            for data in (lines[:-1], [*lines, lines[-1]]):
                path.write_text("\n".join(data) + "\n")
                with self.subTest(path=path.name, rows=len(data)), self.assertRaises(ValueError):
                    self.select()
            path.write_text(old)

    def test_check_full_and_live_tree_even_outside_selection(self):
        i = np.flatnonzero(self.keys[:, 0] == 956)[0]
        for table in (self.full, self.live):
            table[i, -1] = 1
            with self.assertRaises(ValueError):
                self.select()
            table[i, -1] = 0

    def test_missing_model_never_triggers_a_fit(self):
        path = self.root / "models" / "1411.bin"
        path.unlink()
        with self.assertRaises(OSError):
            self.select()
        self.assertFalse(path.exists())
