import unittest
from pathlib import Path
from tempfile import TemporaryDirectory

import numpy as np

from scripts.campaign import acquire, logs
from scripts.campaign import population as pop
from scripts.campaign.streams import Purpose, stream


@unittest.skipUnless(
    Path("target/release/cam-campaign").is_file(), "build cam-campaign"
)
class Streams(unittest.TestCase):
    def test_only_paid_receipts_enter_a_training_file(self):
        with TemporaryDirectory() as tmp:
            root = Path(tmp) / "demo"
            acquire.generate(root, 0, example=True)
            with self.assertRaises(FileExistsError):
                acquire.generate(root, 0, example=True)
            self.assertEqual(
                sorted(p.name for p in (root / "paid").iterdir()),
                [f"{i}.npy" for i in range(6)],
            )
            laws = np.load(root / "private/laws.npy", allow_pickle=False)
            self.assertEqual(laws.shape, (2, 1, 8, 2, 3))
            truth = np.load(root / "private/profiles.npy", allow_pickle=False)
            self.assertEqual(truth.shape, (2, 1, 1, 512, 4))
            ours = pop.sample(
                pop.task(0, 0, 0), 4096, stream(Purpose.PIECES, 0, 0, 0, 0)
            )
            np.testing.assert_array_equal(ours[:512], truth[0, 0, 0])
            self.assertFalse(np.array_equal(truth[1], truth[0]))
            for rule in logs.Rule:
                data = logs.read(root / "paid", rule)
                self.assertEqual(data.shape, (2, 1, 1, 512, 4, 2))
                self.assertEqual(data.dtype, np.uint8)
                self.assertFalse(data.flags.writeable)
                np.testing.assert_array_equal(data[..., 0], truth // 10 + 1)
                survey = np.load(
                    root / "private" / f"{int(rule)}.npy", allow_pickle=False
                )
                self.assertEqual(survey.shape, (2, 1, 1, 512, 6))
                np.testing.assert_array_equal(
                    survey[..., 1], 4 + (data[..., 1] > 0).sum(axis=-1)
                )
            (root / "private").rename(root / "inaccessible")
            data = logs.read(root / "paid", 3)
            self.assertEqual(data.shape[3], 512)
            wrong = data.copy()
            wrong[0, 0, 0, 0, 0, 0] = 0
            np.save(root / "paid/3.npy", wrong)
            with self.assertRaises(ValueError):
                logs.read(root / "paid", 3)
