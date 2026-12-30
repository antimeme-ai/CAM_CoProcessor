import unittest
from pathlib import Path

import numpy as np

from scripts.campaign import development, layout, population


class Selection(unittest.TestCase):
    def test_select_strength_on_matching_tasks_without_rounding_or_dropping_repeats(
        self,
    ):
        y = np.zeros((2, 12, 3, 3))
        y[..., 0] = 1
        y[..., 1] = 1 + 9.0e-12
        self.assertEqual(development.select(y), 0)
        y[..., 2] = 1 + 1.1e-11
        self.assertEqual(development.select(y), 1)
        y[1, 2, 2, 2] = 5
        self.assertEqual(development.select(y), 2)
        y[0, 0, 1, 1] = np.nan
        with self.assertRaises(ValueError):
            development.select(y)

    @unittest.skipUnless(
        Path("target/release/cam-campaign").is_file(), "build cam-campaign"
    )
    def test_order_and_repetition_survive_compilation_and_delivery(self):
        law = np.stack([population.study(i, 2) for i in [0, 1]])
        policies = np.zeros((2, 2, 3, 2, 2, 285), np.uint8)
        every = np.array(
            [
                (2 if a > 0 else 3) + (28 if a + b == 2 else 0)
                for _, a, b in layout.STATES
            ],
            np.uint8,
        )
        policies[:, :, 0, 0, 1] = every
        policies[:, :, 1, 1, 0] = every
        policies[:, :, 2, 0] = every
        y = development.evaluate(law, policies)
        expected = 66.8 + 1.6 * (12 * (1 - law[..., 0].mean(2) / 100) - 6.5).sum(-1)
        self.assertEqual(y.shape, (2, 2, 3, 2, 2))
        for i, j, k in np.ndindex(3, 2, 2):
            target = expected if np.any(policies[0, 0, i, j, k]) else 66.8
            np.testing.assert_allclose(y[:, :, i, j, k], target, atol=1.0e-12, rtol=0)

    def test_evaluation_streams_are_never_valid_for_development_selection(self):
        for shape in [(2, 96, 3, 64, 4, 2), (2, 6, 6, 512, 4, 2), (2, 12, 3, 64, 4, 2)]:
            with self.assertRaises(ValueError):
                development.training(np.zeros(shape, np.uint8))


class DevelopmentBoundary(unittest.TestCase):
    def test_wrong_header_is_refused_before_any_comparison_receipt_is_processed(self):
        from unittest.mock import patch

        header = np.broadcast_to(np.uint8(0), (2, 96, 3, 4096, 4, 2))
        with (
            patch("numpy.load", return_value=header),
            patch(
                "scripts.campaign.logs.validate",
                side_effect=AssertionError("read comparison"),
            ),
            self.assertRaises(ValueError),
        ):
            development.strength(Path("unused"), Path("unused"))
