"""Independent predictions about a completed cam-life study or small run.

Set CAM_LIFE_RESULTS to its output directory. Numbers come from the design
reviews, prior one-piece experiment and the explicit body law.
"""

import csv
import os
import unittest
from pathlib import Path


def records(name):
    with (Path(os.environ["CAM_LIFE_RESULTS"]) / f"{name}.tsv").open() as source:
        for record in csv.DictReader(source, delimiter="\t"):
            yield {k: int(v) for k, v in record.items()}


@unittest.skipUnless(
    os.environ.get("CAM_LIFE_RESULTS"), "set CAM_LIFE_RESULTS to the cam-life study"
)
class Experience(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.n = next(v["goals"] for v in records("future") if v["fold"] == 2)
        cls.totals = {v["policy"]: v for v in records("policies")}

    def test_paid_diagnosis_is_observed_on_an_unfinished_goal(self):
        rows = list(records("witness"))
        self.assertEqual(len(rows), 16)
        for depth, optional in ((3, 144), (5, 252)):
            group = [v for v in rows if v["depth"] == depth]
            self.assertEqual(sum(v["O"] for v in group), optional)
            for i, t in enumerate(group):
                value = (depth - (i % 2)) * (3 - i // 2 % 2) // 3
                self.assertEqual(
                    (t["body"], t["y1"], t["y2"]), (i + 1, value, value * (i // 4))
                )
                self.assertEqual(
                    [t[k] for k in ("n", "probes", "W", "V", "D", "P")],
                    [2, 1, 3, 0, 0, 0],
                )
                if depth == 5:
                    self.assertEqual(t["mask"], 1 << i)

    def test_timing_and_ties_can_change_what_was_asked(self):
        questions = {}
        for v in records("queries"):
            if v["goal"] in (911, 1102, 1130, 1442):
                questions.setdefault(v["goal"], []).append(v)
        for g, goal, protocol, late in [
            (911, 15, [15, 1, 1], [15, 1, 1, 1, 1, 1, 1, 1]),
            (1102, 68, [17, 1, 68], [17, 1, 1, 1, 1, 68, 1, 1]),
            (1130, 15, [12, 15, 15], [12, 8, 4, 2, 1, 12, 2, 1]),
            (1442, 15, [1, 15, 7], [1, 8, 4, 2, 1, 4, 2, 1]),
        ]:
            group = questions[g]
            self.assertEqual(
                [v["base"] for v in group], [255, 136, 68, 34, 17, 204, 34, 17]
            )
            self.assertEqual([v["by_goal"] for v in group], [goal] * 8)
            self.assertEqual(
                [v["by_history"] for v in group],
                [protocol[v["history"]] for v in group],
            )
            self.assertEqual([v["by_reading"] for v in group], late)
        group = [v for v in questions[1102] if v["history"] == 2]
        self.assertEqual(
            [sum(v[k] for v in group) for k in ("D", "O", "rule_O")], [8, 1010, 1025]
        )

    def test_the_first_excess_can_precede_a_contradiction_or_be_silent(self):
        expected = {
            # Same score and valid first partition as a tree on 903.
            (902, 0, 1, 6): (1918, 1, 1, 1, 0, 8, 10, 14),
            (901, 1, 4, 1): (3317, 1, 0, 1, 0, 7, 0, 25),
            (1082, 0, 1, 5): (1918, 2, 1, 0, 1, 0, 30, 41),
        }
        seen = {}
        for v in records("swaps"):
            if v["goal"] > 1082:
                break
            key = (v["goal"], v["history"], v["old"], v["new"])
            if v["contract"] == 1 and key in expected:
                seen[key] = tuple(
                    v[k]
                    for k in (
                        "code1",
                        "n",
                        "first_loss",
                        "conflict",
                        "D",
                        "W",
                        "V",
                        "O",
                    )
                )
        self.assertEqual(seen, expected)

    def test_asymmetric_bounds_and_fitting_predictions(self):
        if self.n != 720:
            self.skipTest("requires the full study")
        rows = list(records("retention"))
        for fold, expected in enumerate(
            (
                ([305331, 453336, 433198], [305154, 453336, 432494]),
                ([214601, 335808, 318442], [214410, 335808, 317738]),
            ),
            1,
        ):
            fixed = [v for v in rows if v["fold"] == fold and v["kind"] == 2]
            self.assertEqual(len(fixed), 381)
            for field, counts in zip(("D", "rule_D"), expected):
                self.assertEqual(
                    [
                        sum(v[field] for v in fixed if v["history"] == h)
                        for h in range(3)
                    ],
                    counts,
                )
        self.assertEqual({v["id"] for v in rows if v["kind"] in (7, 8)}, {15})
        held = [v for v in rows if v["fold"] == 2]
        for prop, count in enumerate(
            [3412, 3548, 3630, 3792, 10448, 10894, 11232, 11772]
        ):
            cases = [v for v in held if v["kind"] == 1 and v["id"] == prop]
            self.assertEqual(
                [sum(v[k] for v in cases) for k in ("D", "rule_D")], [count, count]
            )
            if prop == 0:
                for prefix, expected in [
                    ("", [6802, 237603, 33572, 2336439, 4668]),
                    ("rule_", [6802, 263391, 32320, 2402561, 2812]),
                ]:
                    self.assertEqual(
                        [
                            sum(v[prefix + k] for v in cases)
                            for k in ("P", "W", "I", "O", "probes")
                        ],
                        expected,
                    )
        for kind, count in [(3, 10448), (4, 10564), (5, 10594), (6, 10594)]:
            self.assertEqual(sum(v["D"] for v in held if v["kind"] == kind), count)

    def test_trial_mass_and_information_bounds(self):
        self.assertEqual(set(self.totals), set(range(1, 10)))
        for v in self.totals.values():
            self.assertEqual(v["trials"], self.n**2 * 8)
            self.assertEqual(v["accepted"], v["trials"] + v["both"] - v["neither"])
        for c, (old, conflict) in enumerate([(1, 88), (4, 0), (2, 88), (8, 0)], 1):
            group = [v for v in records("expiry") if v["contract"] == c]
            valid = [v for v in group if v["valid"]]
            self.assertEqual(sum(v["trials"] for v in group), self.n * 192)
            self.assertEqual(sum(v["trials"] for v in valid), self.n * 24 * old)
            self.assertEqual(
                sum(v["prefix_conflict"] for v in group), self.n * conflict
            )
            self.assertEqual(
                sum(v["false"] + v["V"] + v["later_conflict"] for v in valid), 0
            )
            if self.n == 720:
                self.assertEqual(
                    sum(v["C"] for v in valid), [11772, 41792, 7584, 27296][c - 1]
                )
        if self.n == 720:
            accepted = [0] + [self.totals[i]["accepted"] for i in range(1, 10)]
            self.assertEqual(
                (accepted[1], accepted[4], accepted[9]), (1103040, 2825280, 5650560)
            )
            self.assertLessEqual(accepted[8], 3376718)
            self.assertGreaterEqual(accepted[8] - accepted[6], 80)
            self.assertGreaterEqual(accepted[8] - accepted[7], 82)
            group = [v for v in records("masks") if v["policy"] == 2]
            self.assertEqual(
                [
                    sum(v["trials"] for v in group if v["delivered"] == mask)
                    for mask in (15, 240, 255)
                ],
                [720 * n for n in (162, 162, 5436)],
            )
