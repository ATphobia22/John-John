"""Recursive directory / archive crawler.

Walks a root directory, skips ``.venv`` / ``.git`` / ``__pycache__``, opens
``.zip`` / ``.tar`` / ``.tar.gz`` / ``.7z`` archives (7z only when ``py7zr``
is installed, otherwise the archive is quarantine-logged), and returns one
:class:`FileRecord` per file (archive members included, addressed as
``archive.zip!/member/path``).

Every record carries the SHA-256 of the raw bytes, the SHA-256 of the
normalized text, and a deterministic 128-permutation MinHash signature
(``hashlib.sha256`` only, fixed seed) so exact and near duplicates can be
detected. One bad file never aborts the crawl: it is quarantine-logged and
the walk continues.
"""

from __future__ import annotations

import hashlib
import io
import mimetypes
import re
import tarfile
import unicodedata
import zipfile
from dataclasses import dataclass, field
from pathlib import Path
from typing import Iterable, Optional

from data_wrangling.cleaning import detect_encoding, fix_text
from data_wrangling.quarantine import QuarantineLog, get_default_log

SKIP_DIRS = {".venv", ".git", "__pycache__"}
ARCHIVE_SUFFIXES = (".zip", ".tar", ".tar.gz", ".tgz", ".7z")
NUM_PERMS = 128
SHINGLE_SIZE = 5
MAX_SHINGLES = 5000

_MIME_BY_EXT = {
    ".pdf": "application/pdf",
    ".txt": "text/plain",
    ".md": "text/markdown",
    ".csv": "text/csv",
    ".json": "application/json",
    ".py": "text/x-python",
    ".js": "text/javascript",
    ".ts": "text/typescript",
    ".tsx": "text/typescript",
    ".html": "text/html",
    ".xml": "application/xml",
    ".zip": "application/zip",
    ".tar": "application/x-tar",
    ".gz": "application/gzip",
    ".7z": "application/x-7z-compressed",
    ".png": "image/png",
    ".jpg": "image/jpeg",
    ".jpeg": "image/jpeg",
    ".mp3": "audio/mpeg",
    ".mp4": "video/mp4",
    ".docx": "application/vnd.openxmlformats-officedocument.wordprocessingml.document",
    ".xlsx": "application/vnd.openxmlformats-officedocument.spreadsheetml.sheet",
}


@dataclass
class FileRecord:
    path: str
    size_bytes: int
    sha256: str
    normalized_sha256: str
    minhash: list[int] = field(default_factory=list)
    mime_kind: str = "application/octet-stream"
    modified_time: float = 0.0


# ---------------------------------------------------------------------------
# Text normalization / hashing
# ---------------------------------------------------------------------------

_WS_RE = re.compile(r"\s+")


def normalize_text(raw: bytes | str) -> str:
    """Decode, repair mojibake, lowercase, collapse whitespace/punctuation.

    The normalized form is what the normalized SHA-256 and the MinHash are
    computed over, so near-identical documents hash alike.
    """
    if isinstance(raw, bytes):
        text = fix_text(raw, encoding=detect_encoding(raw))
    else:
        text = fix_text(raw)
    text = unicodedata.normalize("NFKD", text)
    text = "".join(ch for ch in text if not unicodedata.combining(ch))
    text = text.lower()
    text = re.sub(r"[^\w\s]", " ", text)
    return _WS_RE.sub(" ", text).strip()


def sha256_hex(data: bytes) -> str:
    return hashlib.sha256(data).hexdigest()


def normalized_sha256(raw: bytes | str) -> str:
    return hashlib.sha256(normalize_text(raw).encode("utf-8")).hexdigest()


def _shingles(normalized: str, k: int = SHINGLE_SIZE) -> list[str]:
    words = normalized.split()
    if not words:
        return []
    if len(words) < k:
        return [" ".join(words)]
    shingles = [" ".join(words[i:i + k]) for i in range(len(words) - k + 1)]
    if len(shingles) > MAX_SHINGLES:
        step = len(shingles) / MAX_SHINGLES
        shingles = [shingles[int(i * step)] for i in range(MAX_SHINGLES)]
    return shingles


def _shingle_hash(shingle: str) -> int:
    return int.from_bytes(hashlib.sha256(shingle.encode("utf-8")).digest()[:8], "big")


def minhash_signature(text: bytes | str, num_perm: int = NUM_PERMS) -> list[int]:
    """Deterministic MinHash: 128 permutations, ``sha256`` only, fixed seed.

    Permutation ``i`` hashes ``f"{i}:{shingle_hash}"`` and keeps the minimum,
    so the signature depends only on the content, never on process state.
    """
    normalized = normalize_text(text)
    hashes = [_shingle_hash(s) for s in _shingles(normalized)]
    if not hashes:
        return [0] * num_perm
    signature: list[int] = []
    for perm in range(num_perm):
        best: Optional[int] = None
        for h in hashes:
            candidate = int.from_bytes(
                hashlib.sha256(f"{perm}:{h}".encode("ascii")).digest()[:8], "big"
            )
            if best is None or candidate < best:
                best = candidate
        signature.append(best if best is not None else 0)
    return signature


def jaccard_estimate(sig_a: list[int], sig_b: list[int]) -> float:
    """Estimated Jaccard similarity from two equal-length MinHash signatures."""
    if not sig_a or not sig_b or len(sig_a) != len(sig_b):
        return 0.0
    matches = sum(1 for a, b in zip(sig_a, sig_b) if a == b)
    return matches / len(sig_a)


# ---------------------------------------------------------------------------
# Duplicate detection
# ---------------------------------------------------------------------------

def find_exact_duplicates(records: Iterable[FileRecord]) -> list[list[FileRecord]]:
    """Groups of records sharing the same raw SHA-256 (groups of size >= 2)."""
    by_hash: dict[str, list[FileRecord]] = {}
    for record in records:
        by_hash.setdefault(record.sha256, []).append(record)
    return [group for group in by_hash.values() if len(group) > 1]


def find_near_duplicates(
    records: Iterable[FileRecord], threshold: float = 0.8
) -> list[tuple[FileRecord, FileRecord, float]]:
    """Pairs whose MinHash Jaccard estimate is >= ``threshold`` (default 0.8)."""
    items = list(records)
    pairs: list[tuple[FileRecord, FileRecord, float]] = []
    for i in range(len(items)):
        for j in range(i + 1, len(items)):
            score = jaccard_estimate(items[i].minhash, items[j].minhash)
            if score >= threshold:
                pairs.append((items[i], items[j], score))
    return pairs


# ---------------------------------------------------------------------------
# Crawler
# ---------------------------------------------------------------------------

def _mime_kind(path: str) -> str:
    suffix = Path(path).suffix.lower()
    if suffix in _MIME_BY_EXT:
        return _MIME_BY_EXT[suffix]
    guessed, _ = mimetypes.guess_type(path)
    return guessed or "application/octet-stream"


def _is_archive(path: str) -> bool:
    lower = path.lower()
    return lower.endswith(ARCHIVE_SUFFIXES)


def _make_record(
    path: str, data: bytes, mime_kind: str, modified_time: float
) -> FileRecord:
    return FileRecord(
        path=path,
        size_bytes=len(data),
        sha256=sha256_hex(data),
        normalized_sha256=normalized_sha256(data),
        minhash=minhash_signature(data),
        mime_kind=mime_kind,
        modified_time=modified_time,
    )


def _iter_archive_members(
    name: str, data: bytes, quarantine: QuarantineLog
) -> Iterable[tuple[str, bytes]]:
    """Yield ``(member_path, member_bytes)`` for a supported archive.

    Unsupported 7z (no ``py7zr``) and corrupt archives yield nothing and are
    quarantine-logged by the caller via the raised/returned handling below.
    """
    lower = name.lower()
    try:
        if lower.endswith(".zip"):
            with zipfile.ZipFile(io.BytesIO(data)) as zf:
                for info in zf.infolist():
                    if info.is_dir():
                        continue
                    yield info.filename, zf.read(info.filename)
        elif lower.endswith((".tar", ".tar.gz", ".tgz")):
            with tarfile.open(fileobj=io.BytesIO(data), mode="r:*") as tf:
                for member in tf.getmembers():
                    if not member.isfile():
                        continue
                    extracted = tf.extractfile(member)
                    if extracted is not None:
                        yield member.name, extracted.read()
        elif lower.endswith(".7z"):
            try:
                import py7zr  # type: ignore
            except ImportError:
                quarantine.log(
                    name,
                    reason="7z archive skipped: py7zr not installed",
                    sha256=sha256_hex(data),
                )
                return
            with py7zr.SevenZipFile(io.BytesIO(data), mode="r") as zf:
                for member_name, bio in zf.readall().items():
                    yield member_name, bio.read()
    except (zipfile.BadZipFile, tarfile.TarError, EOFError, OSError) as exc:
        quarantine.log(name, reason=f"corrupt archive: {exc}", sha256=sha256_hex(data))


def _process_bytes(
    display_path: str,
    data: bytes,
    modified_time: float,
    quarantine: QuarantineLog,
    records: list[FileRecord],
    depth: int = 0,
) -> None:
    """Record one blob; if it is an archive, also record its members."""
    record = _make_record(display_path, data, _mime_kind(display_path), modified_time)
    records.append(record)
    if _is_archive(display_path) and depth < 2:
        for member_name, member_data in _iter_archive_members(
            display_path, data, quarantine
        ):
            member_path = f"{display_path}!/{member_name}"
            _process_bytes(
                member_path, member_data, modified_time, quarantine, records,
                depth=depth + 1,
            )


def crawl(
    root: str | Path,
    quarantine_log: Optional[QuarantineLog] = None,
    follow_symlinks: bool = False,
) -> list[FileRecord]:
    """Recursively crawl ``root`` and return one :class:`FileRecord` per file.

    Skips ``.venv``, ``.git`` and ``__pycache__`` directories. A file that
    cannot be read is quarantine-logged and skipped; the crawl continues.
    """
    root_path = Path(root)
    quarantine = quarantine_log if quarantine_log is not None else get_default_log()
    records: list[FileRecord] = []
    if not root_path.exists():
        quarantine.log(str(root_path), reason="crawl root does not exist")
        return records
    if root_path.is_file():
        try:
            data = root_path.read_bytes()
        except OSError as exc:
            quarantine.log(str(root_path), reason=f"unreadable file: {exc}")
            return records
        _process_bytes(
            str(root_path), data, root_path.stat().st_mtime, quarantine, records
        )
        return records

    for dirpath, dirnames, filenames in root_path.walk(follow_symlinks=follow_symlinks):
        dirnames[:] = [d for d in dirnames if d not in SKIP_DIRS]
        for filename in sorted(filenames):
            file_path = Path(dirpath) / filename
            try:
                data = file_path.read_bytes()
                mtime = file_path.stat().st_mtime
            except OSError as exc:
                quarantine.log(str(file_path), reason=f"unreadable file: {exc}")
                continue
            try:
                _process_bytes(str(file_path), data, mtime, quarantine, records)
            except Exception as exc:  # never let one bad file kill the crawl
                quarantine.log(
                    str(file_path),
                    reason=f"crawl failed: {exc}",
                    sha256=sha256_hex(data),
                )
    return records
