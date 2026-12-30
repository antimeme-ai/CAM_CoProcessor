"""Standard controller example. All inputs are small public records."""

import unittest
from pathlib import Path

import numpy as np

from scripts.campaign import sample

DIRECTORY = Path("docs/results/campaign/controller")
RELEASE = "70dfb212a883cd4754019acb7e7d13859dc64a05f14721ea44abefc5ac1d1aac"
INDEX = "678668f7010c4201237eb875e74250dfc1e84e14fba042acd56f136ab66926dd"


class Standard(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.library = sample.open_all(DIRECTORY, RELEASE, index_sha256=INDEX)

    def test_selected_fit_can_pay_to_find_out(self):
        self.assertEqual(len(self.library), 30)
        live, higher = self.library[3010]
        erased = self.library[3012][0]
        self.assertEqual((live.code[3], higher.code[3], erased.code[3]), (7, 0, 0))
        left = live.price
        np.testing.assert_array_less(left.first[3], 0)
        np.testing.assert_allclose(left.first[3], erased.price.first[3])
        self.assertAlmostEqual(left.amount(3, 7), 0.039262794945, 11)
        self.assertAlmostEqual(left.amount(3, 3), -0.365972743611, 11)
        self.assertLess(left.amount(3, 6), 0)
        self.assertLess(higher.price.amount(3, 7), 0)
        self.assertEqual(self.library[2221][1].code[3], 6)

    def test_published_example_uses_both_prices(self):
        for choices in self.library.values():
            self.assertEqual([x.price.fee for x in choices], [13, 14])
            for i, x in enumerate(choices):
                for row in [0, 1, 2, 3, 4, 10, 11, 12, 13]:
                    quote = x.price
                    values = [quote.amount(row, t) for t in quote.proposed[row]]
                    self.assertLessEqual(
                        max(*values, 0) - quote.amount(row, x.code[row]), 1.01e-11
                    )
