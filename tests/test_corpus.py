"""Small original files exercise the same transfer and restore functions as the CLI."""

from __future__ import annotations

import contextlib
import hashlib
import io
from pathlib import Path
import tarfile
import tempfile
import unittest
from unittest.mock import patch

from scripts import corpus


class RestorationTests(unittest.TestCase):
    def setUp(self):
        temp = tempfile.TemporaryDirectory()
        self.addCleanup(temp.cleanup)
        self.root = Path(temp.name)
        self.ledgers = self.root / "ledgers"
        self.ledgers.mkdir()
        self.header = Path("papers/manifests/00_header.tsv").read_text()
        self.ledger = self.ledgers / "01_example.tsv"

    def record(self, payload=b"hello", kind="data", filename="quarantine/01/example"):
        rev = "a" * 40
        self.row = (
            f"1234\t{kind}\tAuthor\tArticle\t{rev}\tterms\t2026-03-10\t"
            f"https://example.org/{rev}\t{filename}\t{len(payload)}\t"
            f"{hashlib.sha256(payload).hexdigest()}\n"
        )
        self.ledger.write_text(self.header + self.row)
        return corpus.read_records(self.ledgers)[1234]

    def test_bulk_selector_must_be_explicit(self):
        record = self.record()
        with patch("sys.argv", ["corpus", "fetch", "--a"]), \
                patch.object(corpus, "read_records", return_value={1234: record}), \
                patch.object(corpus, "fetch", return_value=corpus.ROOT / record.path) as fetch, \
                contextlib.redirect_stderr(io.StringIO()), contextlib.redirect_stdout(io.StringIO()):
            with self.assertRaises(SystemExit) as error:
                corpus.main()
            self.assertEqual(error.exception.code, 2)
            fetch.assert_not_called()

    def test_conflicting_manifests(self):
        self.record()
        for bad in (self.row, self.row.replace("1234\t", "1160\t")):
            self.ledger.write_text(self.header + self.row + bad)
            with self.assertRaises(ValueError):
                corpus.read_records(self.ledgers)

    def test_manifest_paths_and_transport(self):
        self.record()
        for old, new in [
            ("quarantine/01", "quarantine/02"),
            ("quarantine/01", "quarantine/01/.."),
            ("quarantine/01", "/home"),
            ("quarantine/01", "docs"),
            ("quarantine/01", "quarantine/01/."),
            ("https:", "http:"),
            ("example.org", "user:pass@example.org"),
        ]:
            with self.subTest(new=new), self.assertRaises(ValueError):
                self.ledger.write_text(self.header + self.row.replace(old, new))
                corpus.read_records(self.ledgers)

    def test_verified_cache_hit_and_refusal_to_overwrite(self):
        rec = self.record()
        path = self.root / rec.path
        calls = []

        def send(record, tmp):
            calls.append(record.id)
            tmp.write_bytes(b"hello")

        self.assertEqual(corpus.fetch(rec, self.root, send), path)
        self.assertEqual(corpus.fetch(rec, self.root, send), path)
        path.write_bytes(b"hullo")
        with self.assertRaises(ValueError):
            corpus.fetch(rec, self.root, send)
        self.assertEqual(path.read_bytes(), b"hullo")
        self.assertEqual(calls, [1234])

    def test_no_partial_or_replaced_files(self):
        rec = self.record()
        path = self.root / rec.path

        def interrupted(_, tmp):
            tmp.write_bytes(b"hel")
            raise OSError("closed")

        for transport in (interrupted, lambda _, tmp: tmp.write_bytes(b"hi"),
                          lambda _, tmp: tmp.write_bytes(b"hullo")):
            with self.assertRaises((ValueError, OSError)):
                corpus.fetch(rec, self.root, transport)
            self.assertEqual(list(path.parent.iterdir()), [])

        def competing_writer(_, tmp):
            tmp.write_bytes(b"hello")
            path.write_bytes(b"theirs")

        with self.assertRaises((ValueError, OSError)):
            corpus.fetch(rec, self.root, competing_writer)
        self.assertEqual(path.read_bytes(), b"theirs")

    def test_never_follow_a_destination_link(self):
        rec = self.record()
        (self.root / "quarantine").symlink_to(self.ledgers, target_is_directory=True)
        with self.assertRaises((ValueError, OSError)):
            corpus.fetch(rec, self.root, lambda _, tmp: tmp.write_bytes(b"hello"))
        self.assertFalse((self.ledgers / "01").exists())

    def archive(self, entries):
        data = io.BytesIO()
        with tarfile.open(fileobj=data, mode="w:gz") as archive:
            for name in entries:
                member = tarfile.TarInfo(name)
                member.mode = 0o755
                if name.endswith("link"):
                    member.type = tarfile.SYMTYPE
                    member.linkname = "/outside"
                else:
                    member.size = 5
                archive.addfile(member, io.BytesIO(b"hello"))
        raw = data.getvalue()
        rec = self.record(raw, "repo", "quarantine/01/src.tar.gz")
        original = self.root / rec.path
        original.parent.mkdir(parents=True, exist_ok=True)
        original.write_bytes(raw)
        return rec

    def test_clean_copy_preserves_original(self):
        rec = self.archive(["code/main", "code/link", "code/.git/refs/heads/main",
                            "code/sub/.git", "code/__MACOSX/other", "code/._tmp"])
        src = corpus.extract(rec, self.root)
        self.assertEqual(src, self.root / "quarantine/src/1234")
        self.assertEqual([p.relative_to(src).as_posix() for p in src.rglob("*")
                          if not p.is_dir()], ["code/main"])
        main = src / "code/main"
        self.assertEqual(main.read_bytes(), b"hello")
        self.assertFalse(main.stat().st_mode & 0o111)
        main.write_text("separate")
        with self.assertRaises((ValueError, OSError)):
            corpus.extract(rec, self.root)
        self.assertEqual(main.read_text(), "separate")
        self.assertEqual(corpus.verify(rec, self.root), self.root / rec.path)

    def test_late_archive_error_publishes_nothing(self):
        for bad in ["../escape", "/abs", "C:/users/abc", r"repo\x", "repo/file",
                    "repo/sub/../../x"]:
            rec = self.archive(["repo/file", bad])
            with self.subTest(bad=bad), self.assertRaises(ValueError):
                corpus.extract(rec, self.root)
            self.assertFalse((self.root / "quarantine/src/1234").exists())
            self.assertFalse((self.root / "quarantine/src/escape").exists())
