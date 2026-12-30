"""A portable set is a fixed list of numerical fits, views and acquisition sources."""

import os
import unittest
from dataclasses import replace
from hashlib import sha256
from pathlib import Path
from tempfile import TemporaryDirectory

from scripts.campaign import portable, sample, sealed


@unittest.skipUnless(os.environ.get("CAM_CAMPAIGN_SMALL"), "specify a small release")
class Example(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        p = Path(os.environ["CAM_CAMPAIGN_SMALL"])
        ledger = sealed.Ledger.open(p / "issued", 2)
        cls.expected = ledger.root.tobytes().hex()
        t = TemporaryDirectory()
        cls.addClassCleanup(t.cleanup)
        cls.root = Path(t.name) / "out"
        cls.args = p / "fits", p / "issued", cls.root, 2, cls.expected
        sample.export(*cls.args)

    def test_individual_and_joint_membership(self):
        library = sample.open_all(self.root, self.expected)
        self.assertEqual(len(library), 30)
        for methods in library.values():
            self.assertEqual(len(methods), 2)
            for x in methods:
                self.assertEqual(x.code.shape, (285,))
        self.assertEqual({k // 10 for k in library}, set(portable.KEYS))
        with self.assertRaises(ValueError):
            sample.open_all(self.root, "00" * 32)
        with self.assertRaises(FileExistsError):
            sample.export(*self.args)

    def test_index_integrity_even_for_repeated_sources(self):
        path = self.root / "index.tsv"
        before = path.read_text()
        self.assertEqual(len(before.splitlines()), 61)
        try:
            path.write_text(before.replace("\t3010\t", "\t3011\t"))
            self.assertNotEqual(path.read_text(), before)
            with self.assertRaises(ValueError):
                sample.open_all(self.root, self.expected)
        finally:
            path.write_text(before)
        path = self.root / "301.npz"
        data = path.read_bytes()
        try:
            path.write_bytes((self.root / "351.npz").read_bytes())
            with self.assertRaises(ValueError):
                sample.open_all(self.root, self.expected)
        finally:
            path.write_bytes(data)

    def test_single_file_needs_only_its_own_rule(self):
        file = portable.File.open(self.root / "222.npz")
        self.assertEqual(file.header.tolist(), [1, 0, 0, 0, 0, 0, 512, 222, 128, -1, 1])
        self.assertFalse(
            any((self.root / t).exists() for t in ("paid", "private", "work"))
        )
        self.assertEqual(len(list(self.root.iterdir())), 15)

    def test_collection_agrees_on_each_paid_cell_after_local_reindex(self):
        for k in (301, 222, 224):
            with self.subTest(key=k), TemporaryDirectory() as d:
                root = Path(d)
                rows = []
                for key in portable.KEYS:
                    name = f"{key}.npz"
                    f = portable.File.open(self.root / name)
                    if key == k:
                        log = f.log.copy()
                        if k == 301:
                            log = log[::-1]
                        else:
                            log[[1, 6]] = log[[6, 1]]
                            self.assertTrue((log[:, :, 0] == f.log[:, :, 0]).all())
                            self.assertTrue((log[:, :, 1] != f.log[:, :, 1]).any())
                        f = replace(f, log=log)
                        f.save(root / name)
                    else:
                        (root / name).write_bytes((self.root / name).read_bytes())
                    rows.extend(sample._index(f))
                (root / "index.tsv").write_text(sample._text(rows))
                with self.assertRaises(ValueError):
                    sample.open_all(root, self.expected)

    def test_bind_an_external_index_digest(self):
        pin = sha256((self.root / "index.tsv").read_bytes()).hexdigest()
        self.assertEqual(
            len(sample.open_all(self.root, self.expected, index_sha256=pin)), 30
        )
        with self.assertRaises(ValueError):
            sample.open_all(self.root, self.expected, index_sha256="0" * 64)
