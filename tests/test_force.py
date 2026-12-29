"""Offline adversarial fixtures for NIST label extraction and one-reading replay."""

import io
import unittest
from zipfile import ZipFile

import numpy as np
from numpy.testing import assert_allclose, assert_array_equal

from scripts.force.evidence import (
    check_payloads, force_key, impact_spectrum, load_sheet, numeric_digest, validate_samples,
)
from scripts.force.model import (
    CAL, QUERY, SETUPS, Condition, Method, condition, evaluate, fit, forecast,
    replay, strategies,
)
from scripts.force.signals import bins, h1, label, peak


class ExtractionTests(unittest.TestCase):
    def test_idle_correction_and_resultant(self):
        # Four constant samples, then three bins with AC in orthogonal axes.
        idle = [12.0, -30.0, 0.75]
        values = np.array([[0, 0, 0]] * 4 + [[3, 4, 0], [-3, -4, 0]] * 6)
        a, r = bins(values + idle, idle_samples=4, width=4)
        assert_allclose(a, [0, 5, 5, 5])
        assert_allclose(r, [0, 5, 5, 5])
        self.assertEqual(label(a, r, 0.50).load, 5)
        # A DC shift changes resultant RMS but cannot trigger the activity gate.
        shifted = values + idle
        shifted[4:, 2] += 12
        a, r = bins(shifted, idle_samples=4, width=4)
        self.assertEqual(label(a, r, 0.50).load, 13)

    def test_strict_gate_earliest_tie_trim_and_censor(self):
        a = np.array([0, 10, 10, 10, 5, 10, 10, 10])
        r = np.array([0, 100, 8, 200, 300, 400, 50, 60])
        first = label(a, r, 0.50)
        self.assertEqual((first.start, first.stop, first.load, first.censored), (2, 3, 8, False))
        last = label(a, r, 0.35)
        self.assertEqual((last.start, last.stop, last.load, last.censored), (2, 7, 200, True))
        for bad in ([0, 0, 0], [1, 0, 1, 1], [1, 2, np.nan]):
            with self.assertRaises(ValueError):
                label(np.array(bad), np.ones(len(bad)), 0.50)

    def test_sample_numbers_clock_and_finite_values(self):
        rows = np.array([[1, 0, 1, 2, 3], [2, 0.00002, 4, 5, 6]], dtype=float)
        assert_array_equal(validate_samples(rows, 2), [[1, 2, 3], [4, 5, 6]])
        for i, bad in [(0, 1), (1, 0.00004), (3, np.inf)]:
            changed = rows.copy()
            changed[1, i] = bad
            with self.assertRaises(ValueError):
                validate_samples(changed, 2)
        with self.assertRaises(ValueError):
            validate_samples(rows[:1], 2)

    def test_path_identity_and_signed_speed(self):
        name = "Spindle Velocity = -2500 rpm/Cutting, Setup 01, Pass 03/Pass 03.txt"
        self.assertEqual(force_key(1, name), (1, 1, 3))
        for other in (name.replace("-", "+"), name.replace("2500", "5000"),
                      name.replace("03.txt", "04.txt")):
            with self.assertRaises(ValueError):
                force_key(1, other)

    def test_numerical_duplicates_require_explicit_exclusion(self):
        a = np.array([[0., 1., 2.]])
        self.assertEqual(numeric_digest(a), numeric_digest(np.array([[-0., 1., 2.]], dtype=">f8")))
        self.assertNotEqual(numeric_digest(a), numeric_digest(a + 1))
        rows = [((e, s, p), numeric_digest(a + i * 10 + p))
                for i, (e, s) in enumerate(SETUPS) for p in range(1, 11)]
        rows += [((2, 1, 11), numeric_digest(a)), ((2, 1, 12), numeric_digest(a))]
        check_payloads(rows)
        for bad in (rows[:-1], rows + rows[:1],
                    rows[:-1] + [(rows[-1][0], numeric_digest(a + 50))],
                    [(rows[0][0], rows[1][1])] + rows[1:]):
            with self.assertRaises(ValueError):
                check_payloads(bad)

    def test_worksheet_uses_addresses_and_pass_identity(self):
        # Cell positions arrive out of order. Row number and pass do not coincide.
        strings = ["Setup 1: 3 flute heat shrink holder with cutting in X direction",
                   "positive X", "down", "Pass", "Spindle speed (RPM)", "Axial depth (in)",
                   "Radial immersion (in)", "Feed per tooth (IPT)", "Feedrate (IPM)",
                   "Cut condition", "Stable cut", "Tool diameter (in):", "Flutes:",
                   "Stick out length (in):", "Cutting direction:", "Milling type:",
                   "Tool diameter (mm):", "Stick out length (mm):",
                   "Setup 1: 3 flute short collet holder with cutting in Y direction"]
        cells = {"A1": strings[0], "C3": 0.5, "C4": 3, "C5": 2.951,
                 "C6": strings[1], "C7": strings[2]}
        cells.update({f"B{i}": name for i, name in enumerate(strings[11:16], 3)})
        cells.update({f"{col}9": name for col, name in zip("ABCDEFG", strings[3:10])})
        for row, p in enumerate(reversed(range(1, 19)), start=10):
            rpm = 5000 if 7 <= p <= 12 else 2500
            feed = ((p - 1) % 6 + 1) / 1000
            values = [p, rpm, 0.25, 0.125 if p <= 12 else 0.25, feed, 3 * rpm * feed, "Stable cut"]
            cells.update({f"{col}{row}": val for col, val in zip("ABCDEFG", values)})

        def parse(source):
            entries = []
            for ref, item in reversed(source.items()):
                if isinstance(item, str):
                    entries.append(f'<c r="{ref}" t="s"><v>{strings.index(item)}</v></c>')
                else:
                    entries.append(f'<c r="{ref}"><v>{item}</v></c>')
            doc = "<worksheet><sheetData><row>" + "".join(entries) + "</row></sheetData></worksheet>"
            buf = io.BytesIO()
            with ZipFile(buf, "w") as out:
                out.writestr("xl/worksheets/sheet1.xml", doc)
            with ZipFile(buf) as book:
                return load_sheet(book, strings, (2, 1))

        self.assertEqual(parse(cells)[8], Condition(5000, 2))
        for ref, bad in [("C6", "down"), ("A27", 2), ("E27", 0.002),
                         ("D27", 0.25), ("B27", 5000), ("C3", 1.0)]:
            with self.assertRaises(ValueError):
                parse(cells | {ref: bad})
        for ref, replacement in zip(("B3", "B5", "A1"), strings[16:]):
            with self.subTest(field=ref), self.assertRaises(ValueError):
                parse(cells | {ref: replacement})
        del cells["F27"]
        with self.assertRaises(ValueError):
            parse(cells)


def affine(offset, slope=10):
    return {p: offset + slope * ((p - 1) % 6 + 1) + 100 * (p > 6)
            for p in range(1, 11)}


class ReplayTests(unittest.TestCase):
    def setUp(self):
        self.data = {(1, 1): affine(100), (1, 2): affine(140), (2, 1): affine(120)}
        self.curves = (fit(self.data[1, 1]), fit(self.data[1, 2]))

    def test_global_and_local_updates_and_ablation(self):
        baseline = [140, 160, 240, 260]
        cases = [
            (Method.FROZEN, baseline),
            (Method.PERSIST, [253] * 4),
            (Method.ADD, [163, 183, 263, 283]),
            (Method.ADD_LOCAL, [140, 160, 263, 283]),
            (Method.GAIN, [154, 176, 264, 286]),
            (Method.GAIN_LOCAL, [140, 160, 264, 286]),
            (Method.NEAREST, [160, 180, 260, 280]),
            (Method.NEAREST_LOCAL, [140, 160, 260, 280]),
        ]
        for method, expected in cases:
            with self.subTest(method=method):
                assert_allclose(forecast(self.curves, method, (condition(7), 253)), expected)
                assert_allclose(forecast(self.curves, method, None), baseline)
        flat = fit(affine(0, 0))
        with self.assertRaises(ValueError):
            forecast((flat, flat), Method.GAIN, (condition(1), 1.0))

    def test_agreement_and_closest_source_ties(self):
        self.assertEqual(strategies(self.curves), (1, 1))
        # Two setup 1s intersect at their first observation. Lower pair must win.
        self.data[2, 1] = affine(90, 20)
        self.data[1, 2][1] = 110
        for data in (self.data, dict(reversed(self.data.items()))):
            fold = replay(data, (1, 2))
            assert_allclose(fold.trials[1, Method.NEAREST].prediction, [120, 140, 220, 240])
            self.assertEqual((fold.agree, fold.disagree), (1, 6))

    def test_selection_and_tie_expectation(self):
        actual = np.array([100, 150, 210, 310])
        tied = evaluate(np.full(4, 220.), actual)
        assert_allclose(tied.regret, [67.5, 57.5, 47.5])
        assert_array_equal(tied.probability, np.full((3, 4), 0.25))
        partial = evaluate(np.array([140, 160, 190, 250]), actual)
        assert_array_equal(partial.probability[0], [0.5, 0.5, 0, 0])
        self.assertEqual(partial.regret[0], 25)
        assert_allclose(partial.error, [40, 10, -20, -60])

    def test_unreleased_measurements_cannot_change_predictions_or_actions(self):
        target = (2, 1)
        original = replay(self.data, target)
        for key in SETUPS:
            for p in range(1, 11):
                if (key == target and p != 7) or p in QUERY:
                    self.data[key][p] += 2000 + p
        changed = replay(self.data, target)
        self.assertEqual((original.agree, original.disagree), (changed.agree, changed.disagree))
        for key, trial in original.trials.items():
            if key[0] in (0, 7):
                other = changed.trials[key]
                assert_array_equal(trial.prediction, other.prediction)
                assert_array_equal(trial.probability, other.probability)
                self.assertFalse(np.array_equal(trial.error, other.error))

    def test_fixed_descriptor_reading_changes_action(self):
        def choose(reading):
            self.data[2, 1][7] = reading
            return replay(self.data, (2, 1)).trials[7, Method.ADD_LOCAL]
        before = choose(230)
        after = choose(100)
        self.assertFalse(np.array_equal(before.probability, after.probability))
        assert_array_equal(before.prediction[:2], after.prediction[:2])

    def test_unequal_speed_reversal_from_independent_review(self):
        # Study 03 audit labels rounded to 0.01 N. Tolerances only cover display rounding.
        values = [
            [105.36, 175.55, 228.81, 277.10, 320.77, 362.29, 102.17, 175.61, 217.61, 255.29],
            [124.68, 182.96, 237.44, 282.48, 320.34, 357.29, 123.36, 172.14, 210.67, 246.78],
            [123.75, 173.18, 226.14, 266.45, 316.74, 355.43, 146.08, 190.93, 234.17, 273.37],
        ]
        fold = replay({k: dict(enumerate(v, 1)) for k, v in zip(SETUPS, values)}, (2, 1))
        self.assertEqual((fold.agree, fold.disagree), (5, 7))
        self.assertEqual(len(fold.trials), 1 + 7 * len(CAL))
        for p, method, mae, regret in [(0, Method.FROZEN, 10.06, 14.14),
                                       (7, Method.ADD, 24.68, 26.04),
                                       (7, Method.ADD_LOCAL, 8.71, 0.00)]:
            trial = fold.trials[p, method]
            self.assertAlmostEqual(np.abs(trial.error).mean(), mae, delta=.005)
            self.assertAlmostEqual(trial.regret.mean(), regret, delta=.005)
        self.assertAlmostEqual(fold.trials[7, Method.PERSIST].regret.mean(), 38.38, delta=.005)
        for p in CAL:
            trial = fold.trials[p, Method.PERSIST]
            assert_array_equal(trial.probability, np.full((3, 4), 0.25))
        self.assertAlmostEqual(np.abs(fold.diagnostic.error).mean(), 1.83, delta=.005)
        self.assertAlmostEqual(fold.trials[3, Method.NEAREST].prediction[2], 167.015)


class ImpactTests(unittest.TestCase):
    def test_impact_channel_time_origin_and_known_delay(self):
        # A unit impulse and its one-sample delayed response have known phase.
        rows = [b""] * 23
        rows[14] = b"Samples" + b"\t51200" * 26
        rows[17] = b"Y_Unit_Label" + b"\tV" * 24 + b"\tN\tm/s^2"
        rows[19] = b"X0" + b"\t0" * 26
        rows[20] = b"Delta_X" + b"\t1.953125E-5" * 26
        rows[22] = b"X_Value" + b"\tother" * 24 + b"\tIHF\tAIH\tComment"
        body = b"".join(f"{i / 51200:.8f}".encode() + b"\t0" * 24
                        + f"\t{int(i == 0)}\t{int(i == 1)}\n".encode() for i in range(51200))

        def spectrum():
            return impact_spectrum(io.BytesIO(b"\n".join(rows) + b"\n" + body))

        force, accel = spectrum()[1000 - 100]
        self.assertAlmostEqual(accel / force, np.exp(-2j * np.pi * 1000 / 51200))
        for origins in (b"\t0\t1.953125E-5", b"\t1.953125E-5\t0"):
            rows[19] = b"X0" + b"\t0" * 24 + origins
            with self.subTest(origins=origins), self.assertRaises(ValueError):
                spectrum()

    def test_h1_conjugation_weighting_and_coherence(self):
        h, coherence = h1(np.array([1., 2.]), np.array([1j, 6j]))
        self.assertAlmostEqual(h, 13j / 5)
        self.assertAlmostEqual(coherence, 169 / 185)

    def test_peak_uses_acceleration_before_conversion_and_preserves_phase(self):
        # One modal line with phase lag over a weaker background at lower frequency.
        spectra = np.zeros((2, 901, 2), complex)
        spectra[:, :, 0] = 1
        spectra[:, 0, 1] = 1
        spectra[:, -1, 1] = 3 - 4j
        got = peak(spectra, 100)
        self.assertEqual(got.hz, 1000)
        self.assertEqual(got.response, 3 - 4j)
        self.assertEqual(got.coherence, 1.)
        self.assertAlmostEqual(got.displacement, 5e6 / (2 * np.pi * 1000) ** 2)
        with self.assertRaises(ValueError):
            peak(np.zeros_like(spectra), 100)


class ReportingTests(unittest.TestCase):
    def test_equal_weight_and_censor_summaries_fix_sources(self):
        from scripts.force.report import averages
        data = {(1, 1): affine(100), (1, 2): affine(140), (2, 1): affine(120)}
        # One error of 60 N applied globally. All other observations are exact.
        data[2, 1][1] += 60
        fold = replay(data, (2, 1))
        full = averages(fold, Method.ADD, CAL)
        omitted = averages(fold, Method.ADD, CAL[1:])
        assert_allclose(full[:3], [10, 10, 10])
        assert_allclose(omitted[:3], [0, 0, 0])
        assert_allclose(averages(fold, Method.ADD_LOCAL, CAL)[:3], [5, 10, 0])

    def test_missing_original_fails_before_reading_any_archive(self):
        from contextlib import redirect_stderr
        from unittest.mock import patch
        from scripts.force.__main__ import main
        stderr = io.StringIO()
        with patch("scripts.corpus.verified_path", side_effect=ValueError("missing 3036")), \
                redirect_stderr(stderr):
            self.assertNotEqual(main([]), 0)
        self.assertIn("missing 3036", stderr.getvalue())
