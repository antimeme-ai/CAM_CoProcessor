"""Look up, recover and verify the project’s research originals by numeric ID."""

from __future__ import annotations

import argparse
from dataclasses import dataclass
from datetime import date
import hashlib
import os
from pathlib import Path, PurePosixPath, PureWindowsPath
import re
import shutil
import subprocess
import sys
import tarfile
import tempfile
from urllib.parse import urlsplit

ROOT = Path(__file__).resolve().parents[1]
HEADER = "id\tkind\tauthor\ttitle\trevision\tlicense\tdate_utc\turl\tpath\tbytes\tsha256"


@dataclass(frozen=True)
class Record:
    id: int
    kind: str
    title: str
    url: str
    path: Path
    size: int
    digest: str

    @property
    def lane(self) -> int:
        return self.id // 1000


def _safe_parts(name: str) -> tuple[str, ...]:
    path = PurePosixPath(name)
    if (not path.parts or path.is_absolute() or path.as_posix() != name
            or ".." in path.parts or "\\" in name or PureWindowsPath(name).drive
            or any(ord(char) < 32 for char in name)):
        raise ValueError(f"unsafe relative path {name!r}")
    return path.parts


def _parse(line: str) -> Record:
    values = line.split("\t")
    if len(values) != 11 or not all(values):
        raise ValueError("expected eleven nonempty tab-separated fields")
    key, kind, _, title, revision, _, day, url, target, length, digest = values
    date.fromisoformat(day)
    if not key.isdecimal() or int(key) < 1 or not length.isdecimal() or int(length) < 1:
        raise ValueError("invalid numeric ID or size")
    if not re.fullmatch("[0-9a-f]{64}", digest):
        raise ValueError("invalid SHA-256")
    src = urlsplit(url)
    if src.scheme != "https" or not src.hostname or src.username is not None:
        raise ValueError("expected a public HTTPS URL")
    parts = _safe_parts(target)
    lane = f"{int(key) // 1000:02d}"
    prefix = ("papers", "pdfs", lane) if target.lower().endswith(".pdf") else ("quarantine", lane)
    if parts[:len(prefix)] != prefix or len(parts) <= len(prefix):
        raise ValueError("expected an original inside its numbered lane")
    if kind == "repo" and (not target.endswith(".tar.gz") or
                           not re.fullmatch("[0-9a-f]{40}", revision) or revision not in url):
        raise ValueError("source archive must use a pinned commit")
    return Record(int(key), kind, title, url, Path(target), int(length), digest)


def read_records(directory: Path = ROOT / "papers/manifests") -> dict[int, Record]:
    rows: dict[int, Record] = {}
    paths = set()
    for ledger in sorted(directory.glob("*.tsv")):
        lines = ledger.read_text(encoding="utf-8").splitlines()
        if not lines or lines[0] != HEADER:
            raise ValueError(f"{ledger.name} has an unexpected header")
        for line_no, line in enumerate(lines[1:], 2):
            try:
                row = _parse(line)
                if row.id in rows or row.path in paths:
                    raise ValueError("duplicate ID or destination")
            except ValueError as exc:
                raise ValueError(f"{ledger.name} line {line_no}: {exc}") from exc
            paths.add(row.path)
            rows[row.id] = row
    if not rows:
        raise ValueError("empty corpus manifest")
    return rows


def _destination(root: Path, relative: Path) -> Path:
    path = root
    for part in _safe_parts(relative.as_posix()):
        path /= part
        if path.is_symlink():
            raise ValueError(f"refusing symbolic link at {part}")
    return path


def _check(row: Record, path: Path) -> Path:
    if not path.is_file():
        raise FileNotFoundError(f"missing {row.id}. Run python3 -m scripts.corpus fetch {row.id}")
    if path.stat().st_size != row.size:
        raise ValueError(f"{row.id} has a different size from the manifest")
    with path.open("rb") as stream:
        if hashlib.file_digest(stream, "sha256").hexdigest() != row.digest:
            raise ValueError(f"{row.id} has a different SHA-256 from the manifest")
    return path


def verify(row: Record, root: Path) -> Path:
    return _check(row, _destination(root, row.path))


def verified_path(identifier: int) -> Path:
    """An experiment never initiates a transfer."""
    row = read_records().get(identifier)
    if row is None:
        raise ValueError(f"unknown source ID {identifier}")
    return verify(row, ROOT)


def _download(row: Record, tmp: Path) -> None:
    result = subprocess.run(
        ["curl", "-q", "--fail", "--silent", "--location", "--proto", "=https",
         "--proto-redir", "=https", "--retry", "2", "--connect-timeout", "30",
         "--max-time", "7200", "--max-filesize", str(row.size), "--output", str(tmp),
         "--url", row.url],
        stderr=subprocess.DEVNULL,
    )
    if result.returncode:
        raise OSError(f"curl exited with code {result.returncode} for {row.id}")


def fetch(row: Record, root: Path, transport=_download) -> Path:
    path = _destination(root, row.path)
    if path.exists():
        return _check(row, path)
    path.parent.mkdir(parents=True, exist_ok=True)
    with tempfile.TemporaryDirectory(dir=path.parent) as stage:
        tmp = Path(stage) / "original"
        transport(row, tmp)
        _check(row, tmp)
        # A concurrent writer wins. Never truncate their file or replace a mismatch.
        os.link(tmp, path)
    return path


def _unpack(archive: Path, stage: Path) -> None:
    total = files = 0
    with tarfile.open(archive, "r|gz") as source:
        for index, member in enumerate(source, start=1):
            if index > 100_000:
                raise ValueError("source member limit exceeded")
            parts = _safe_parts(member.name)
            if member.isdir() or member.issym() or member.islnk():
                continue
            if not member.isfile() or not 0 <= member.size <= 256 * 2**20:
                raise ValueError("unexpected source entry type or size")
            total += member.size
            if total > 8 * 2**30:
                raise ValueError("source size limit exceeded")
            if any(part in (".git", ".DS_Store", "Thumbs.db", "__MACOSX", "__pycache__")
                   or part.startswith("._") for part in parts):
                continue
            target = stage.joinpath(*parts)
            target.parent.mkdir(parents=True, exist_ok=True)
            try:
                with source.extractfile(member) as stream, target.open("xb") as out:
                    shutil.copyfileobj(stream, out)
            except FileExistsError as exc:
                raise ValueError("duplicate archive member") from exc
            files += 1
    if not files:
        raise ValueError("empty source snapshot")


def extract(row: Record, root: Path) -> Path:
    if row.kind != "repo":
        raise ValueError("only repository snapshots can be extracted")
    dest = _destination(root, Path("quarantine/src") / str(row.id))
    if dest.exists():
        raise FileExistsError(f"source tree {row.id} already exists")
    src = verify(row, root)
    dest.parent.mkdir(parents=True, exist_ok=True)
    with tempfile.TemporaryDirectory(dir=dest.parent) as tmp:
        stage = Path(tmp) / "tree"
        stage.mkdir()
        _unpack(src, stage)
        stage.rename(dest)
    return dest


def main() -> int:
    cli = argparse.ArgumentParser(description=__doc__, allow_abbrev=False)
    cli.add_argument("command", choices=["list", "fetch", "verify", "extract"])
    cli.add_argument("ids", type=int, nargs="*")
    group = cli.add_mutually_exclusive_group()
    group.add_argument("--lane", type=int)
    group.add_argument("--all", action="store_true")
    cli.add_argument("--root", type=Path, default=ROOT, help="directory for originals and trees")
    args = cli.parse_intermixed_args()
    grouped = args.all or args.lane is not None
    if args.ids and grouped:
        cli.error("use IDs or one group selector")
    if not args.ids and not grouped and args.command != "list":
        cli.error("select individual IDs, --lane N or --all")
    try:
        table = read_records()
    except (OSError, ValueError) as exc:
        cli.error(str(exc))
    unknown = set(args.ids).difference(table)
    if unknown:
        cli.error(f"unknown IDs {sorted(unknown)}")
    rows = [table[key] for key in sorted(set(args.ids) or table)]
    if args.lane is not None:
        rows = [r for r in rows if r.lane == args.lane]
    if grouped and args.command == "extract":
        rows = [r for r in rows if r.kind == "repo"]
    if not rows:
        cli.error("no matching records")
    if args.command == "list":
        for row in rows:
            print(row.id, row.kind, row.size, row.title, sep="\t")
        print(f"{len(rows)} records, {sum(r.size for r in rows):,} bytes", file=sys.stderr)
        return 0
    action = {"fetch": fetch, "verify": verify, "extract": extract}[args.command]
    failures = 0
    for row in rows:
        try:
            path = action(row, args.root)
            print(row.id, path.relative_to(args.root), sep="\t", flush=True)
        except (ValueError, OSError, tarfile.TarError, EOFError) as exc:
            print(f"{row.id} failed: {exc}", file=sys.stderr, flush=True)
            failures += 1
    print(f"{len(rows) - failures} succeeded, {failures} failed", file=sys.stderr)
    return int(failures > 0)


if __name__ == "__main__":
    raise SystemExit(main())
