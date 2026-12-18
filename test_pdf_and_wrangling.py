"""Tests for PDF extraction, dedup/MinHash, canonicalization, quarantine.

The test PDF is built with PyMuPDF (fitz) itself -- no reportlab needed --
with a real heading, prose, and a ruled table, so pdfplumber can extract
the table from the same file.
"""

import hashlib
import json
import zipfile
from pathlib import Path

import fitz
import pytest

from data_wrangling.cleaning import (
    canonicalize_currency,
    canonicalize_date,
    canonicalize_unit,
    fix_text,
)
from data_wrangling.entities import build_canonical_map, extract_entities
from data_wrangling.quarantine import QuarantineLog
from ingestion_parsers.code_parser import parse_code, split_python
from ingestion_parsers.crawler import (
    crawl,
    find_exact_duplicates,
    find_near_duplicates,
    jaccard_estimate,
    minhash_signature,
)
from ingestion_parsers.pdf_parser import parse_pdf
from ingestion_parsers.tabular import normalize_csv, normalize_json
from ingestion_parsers.text_parser import parse_text


# ---------------------------------------------------------------------------
# Helpers
# ---------------------------------------------------------------------------

def build_test_pdf(path: Path) -> Path:
    """One-page PDF: heading (20pt), prose (11pt), ruled 2x3 table."""
    doc = fitz.open()
    page = doc.new_page(width=595, height=842)
    page.insert_text((72, 100), "Flood Report 2026", fontsize=20, fontname="hebo")
    page.insert_text(
        (72, 140),
        "The river gauge at New Harmony read 16.14 feet on the morning.",
        fontsize=11, fontname="helv",
    )
    page.insert_text(
        (72, 160),
        "Water levels rose steadily through the week after the rain.",
        fontsize=11, fontname="helv",
    )
    # Ruled table: 3 rows x 2 cols, origin (72, 200), cells 200x24.
    rows = [["Gauge", "Reading"], ["New Harmony", "16.14"], ["Mt Carmel", "3.90"]]
    x0, y0, cw, ch = 72, 200, 200, 24
    for r, row in enumerate(rows):
        for c, cell in enumerate(row):
            x, y = x0 + c * cw, y0 + r * ch
            page.draw_rect(fitz.Rect(x, y, x + cw, y + ch))
            page.insert_text((x + 6, y + 17), cell, fontsize=11, fontname="helv")
    doc.save(str(path))
    doc.close()
    return path


# ---------------------------------------------------------------------------
# (a) PDF extraction with exact page provenance
# ---------------------------------------------------------------------------

def test_pdf_prose_heading_table_with_page_provenance(tmp_path):
    pdf_path = build_test_pdf(tmp_path / "report.pdf")
    log = QuarantineLog(tmp_path / "quarantine.jsonl")
    doc = parse_pdf(pdf_path, quarantine_log=log)

    assert doc["source_path"] == str(pdf_path)
    assert doc["sha256"] == hashlib.sha256(pdf_path.read_bytes()).hexdigest()
    assert len(doc["pages"]) == 1
    page = doc["pages"][0]
    assert page["page_no"] == 1
    assert page["ocr_needed"] is False

    kinds = {b["kind"] for b in page["blocks"]}
    assert "heading" in kinds, f"no heading block: {page['blocks']}"
    assert "prose" in kinds

    heading = next(b for b in page["blocks"] if b["kind"] == "heading")
    assert heading["text"] == "Flood Report 2026"
    assert heading["heading_level"] == 1
    assert len(heading["bbox"]) == 4

    prose_text = " ".join(b["text"] for b in page["blocks"] if b["kind"] == "prose")
    assert "New Harmony" in prose_text
    assert "16.14 feet" in prose_text

    # Table extracted by pdfplumber from the ruled grid, on the same page.
    assert page["tables"], "pdfplumber found no table on page 1"
    flat = [[str(c).strip() for c in row] for table in page["tables"] for row in table]
    assert ["Gauge", "Reading"] in flat
    assert ["New Harmony", "16.14"] in flat
    assert ["Mt Carmel", "3.90"] in flat

    assert "Flood Report 2026" in doc["text"]
    assert log.list_quarantine() == []


def test_pdf_text_and_code_and_tabular_parsers(tmp_path):
    sections = parse_text(
        "# Title\nIntro line.\n\n## Gauge readings\n16.14 ft at New Harmony.\n"
    )
    assert sections[0]["heading_path"] == ["Title"]
    assert sections[1]["heading_path"] == ["Title", "Gauge readings"]
    assert sections[1]["level"] == 2
    assert "16.14 ft" in sections[1]["text"]
    assert sections[0]["line_start"] == 1

    chunks = split_python(
        '"""Module doc."""\n\n\ndef add(a, b):\n    """Add two numbers."""\n'
        "    return a + b\n\n\nclass Gauge:\n    def read(self):\n        return 1\n"
    )
    symbols = {c["symbol"]: c for c in chunks}
    assert symbols["add"]["kind"] == "function"
    assert symbols["add"]["docstring"] == "Add two numbers."
    assert symbols["Gauge"]["kind"] == "class"
    assert symbols["Gauge.read"]["kind"] == "method"
    assert symbols["add"]["line_start"] == 4
    assert "return a + b" in symbols["add"]["text"]

    js = parse_code(
        "export function greet(name) {\n  return 'hi ' + name;\n}\n",
        suffix=".js",
    )
    assert any(c["symbol"] == "greet" and c["kind"] == "function" for c in js)

    csv_path = tmp_path / "gauges.csv"
    csv_path.write_text("gauge,reading,date\nNew Harmony,16.14,2026-11-28\n", encoding="utf-8")
    table = normalize_csv(csv_path)
    assert table["columns"] == ["gauge", "reading", "date"]
    assert table["row_count"] == 1
    assert table["rows"][0]["gauge"] == "New Harmony"
    assert table["dtypes"]["date"] == "date"

    json_path = tmp_path / "data.json"
    json_path.write_text(
        json.dumps([{"a": 1, "b": "x"}, {"a": 2, "b": "y"}]), encoding="utf-8"
    )
    table = normalize_json(json_path)
    assert table["row_count"] == 2
    assert table["dtypes"]["a"] == "int"


# ---------------------------------------------------------------------------
# (b) SHA-256 dedup + MinHash near-dup
# ---------------------------------------------------------------------------

def test_sha256_exact_dedup_and_minhash_near_dup(tmp_path):
    base = (
        "The river gauge at New Harmony read 16.14 feet on the morning of "
        "November 28 2026 after heavy rain fell across the Wabash valley "
        "and the water kept rising through the afternoon hours while crews "
        "checked the levee gates along the Ohio river bank near Mount Vernon "
        "and recorded every reading in the field log for the county engineer "
        "who would review the flood stage data before the evening briefing "
        "with the emergency management team and the local residents waiting "
        "for news about road closures and sandbag stations across the township."
    )
    text_a = base
    # Near-identical: one word changed out of ~90, so true Jaccard stays
    # well above 0.8 (each changed word disturbs up to 5 shingles, so a
    # short text with several changed words would legitimately fall below).
    text_b = base.replace("heavy rain", "steady rain")
    text_c = "Completely different document about baking bread and ovens."

    (tmp_path / "a.txt").write_text(text_a, encoding="utf-8")
    (tmp_path / "b.txt").write_text(text_b, encoding="utf-8")
    (tmp_path / "a_copy.txt").write_text(text_a, encoding="utf-8")
    (tmp_path / "c.txt").write_text(text_c, encoding="utf-8")

    log = QuarantineLog(tmp_path / "quarantine.jsonl")
    records = crawl(tmp_path, quarantine_log=log)
    by_path = {Path(r.path).name: r for r in records}
    assert set(by_path) == {"a.txt", "b.txt", "a_copy.txt", "c.txt"}

    # Exact duplicates share the raw SHA-256.
    assert by_path["a.txt"].sha256 == by_path["a_copy.txt"].sha256
    exact = find_exact_duplicates(records)
    assert len(exact) == 1
    assert {Path(r.path).name for r in exact[0]} == {"a.txt", "a_copy.txt"}

    # Near duplicates: MinHash Jaccard >= 0.8 for the near-identical pair,
    # far below for the unrelated document.
    sig_a, sig_b, sig_c = (
        minhash_signature(text_a),
        minhash_signature(text_b),
        minhash_signature(text_c),
    )
    assert len(sig_a) == 128
    assert jaccard_estimate(sig_a, sig_b) >= 0.8
    assert jaccard_estimate(sig_a, sig_c) < 0.5
    near = find_near_duplicates(records, threshold=0.8)
    near_pairs = {
        frozenset((Path(x.path).name, Path(y.path).name)) for x, y, _ in near
    }
    assert frozenset(("a.txt", "b.txt")) in near_pairs
    assert frozenset(("a.txt", "c.txt")) not in near_pairs
    assert frozenset(("b.txt", "c.txt")) not in near_pairs


def test_crawler_skips_venv_git_pycache_and_reads_zip(tmp_path):
    (tmp_path / ".venv" / "lib").mkdir(parents=True)
    (tmp_path / ".venv" / "lib" / "hidden.txt").write_text("skip me")
    (tmp_path / ".git").mkdir()
    (tmp_path / ".git" / "config").write_text("skip me")
    (tmp_path / "__pycache__").mkdir()
    (tmp_path / "__pycache__" / "mod.pyc").write_bytes(b"\x00\x01")
    (tmp_path / "real.txt").write_text("visible document", encoding="utf-8")
    with zipfile.ZipFile(tmp_path / "bundle.zip", "w") as zf:
        zf.writestr("inside.txt", "zipped document contents")

    log = QuarantineLog(tmp_path / "quarantine.jsonl")
    records = crawl(tmp_path, quarantine_log=log)
    paths = {r.path for r in records}
    assert not any(".venv" in p or ".git" in p or "__pycache__" in p for p in paths)
    assert any(p.endswith("real.txt") for p in paths)
    assert any(p.endswith("bundle.zip!/inside.txt") for p in paths)
    assert any(p.endswith("bundle.zip") for p in paths)
    assert log.list_quarantine() == []


# ---------------------------------------------------------------------------
# (c) Date / unit / currency canonicalization
# ---------------------------------------------------------------------------

@pytest.mark.parametrize("raw,expected", [
    ("2026-11-28", "2026-11-28"),
    ("11/28/2026", "2026-11-28"),
    ("November 28, 2026", "2026-11-28"),
    ("28 November 2026", "2026-11-28"),
    ("20261128", "2026-11-28"),
    ("2026/11/28", "2026-11-28"),
    ("Nov 28, 2026", "2026-11-28"),
])
def test_canonicalize_date_valid(raw, expected):
    assert canonicalize_date(raw) == expected


@pytest.mark.parametrize("raw", ["not a date", "", "2026-13-40", "32/01/2026", None])
def test_canonicalize_date_unparseable_returns_none(raw):
    assert canonicalize_date(raw) is None


@pytest.mark.parametrize("raw,expected", [
    ("12 feet", (12.0, "ft")),
    ("12 ft", (12.0, "ft")),
    ("3.5 meters", (3.5, "m")),
    ("3.5 m", (3.5, "m")),
    ("16.14 ft", (16.14, "ft")),
    ("42", (42.0, "")),
])
def test_canonicalize_unit(raw, expected):
    assert canonicalize_unit(raw) == expected


@pytest.mark.parametrize("raw,expected", [
    ("$1,234.56", 1234.56),
    ("USD 2.5M", 2_500_000.0),
    ("$333,750", 333750.0),
    ("(300)", -300.0),
    ("$1.2K", 1200.0),
])
def test_canonicalize_currency(raw, expected):
    assert canonicalize_currency(raw) == expected


def test_canonicalize_currency_unparseable_returns_none():
    assert canonicalize_currency("no money here") is None
    assert canonicalize_currency("") is None


def test_fix_text_repairs_mojibake():
    assert fix_text("Ã©") == "é"
    assert fix_text(b"caf\xc3\xa9") == "café"


def test_entity_extraction_and_fuzzy_resolution():
    text = (
        "Contact atphobia22@gmail.com about the $333,750 invoice dated "
        "2026-11-28 at 37.845887,-88.005075; see report.pdf for details."
    )
    found = extract_entities(text)
    assert found["emails"] == ["atphobia22@gmail.com"]
    assert found["money"] == [333750.0]
    assert found["dates"] == ["2026-11-28"]
    assert found["coordinates"] == [(37.845887, -88.005075)]
    assert found["file_refs"] == ["report.pdf"]

    mapping = build_canonical_map(
        ["Anthony Tucker", "Tucker, Anthony", "Anthony J. Tucker", "Misty Tucker"]
    )
    assert mapping["Tucker, Anthony"] == mapping["Anthony Tucker"]
    assert mapping["Misty Tucker"] != mapping["Anthony Tucker"]


# ---------------------------------------------------------------------------
# (d) Quarantine logging for a corrupt file
# ---------------------------------------------------------------------------

def test_quarantine_logging_for_corrupt_pdf(tmp_path):
    bad = tmp_path / "corrupt.pdf"
    bad.write_bytes(b"%PDF-1.4\nthis is not a real pdf at all \x00\xff\xfe garbage")
    log_path = tmp_path / "quarantine.jsonl"
    log = QuarantineLog(log_path)

    doc = parse_pdf(bad, quarantine_log=log)
    assert doc["pages"] == []
    assert "error" in doc

    entries = log.list_quarantine()
    assert len(entries) == 1
    assert entries[0]["path"] == str(bad)
    assert entries[0]["sha256"] == hashlib.sha256(bad.read_bytes()).hexdigest()
    assert entries[0]["reason"]
    assert entries[0]["timestamp"]

    # The JSONL file on disk is real, appendable, and re-readable.
    log.log(str(bad), reason="second reason")
    assert len(log.list_quarantine()) == 2
    lines = log_path.read_text(encoding="utf-8").strip().splitlines()
    assert len(lines) == 2
    assert all(json.loads(line) for line in lines)


def test_crawler_quarantines_unsupported_7z(tmp_path):
    fake_7z = tmp_path / "archive.7z"
    fake_7z.write_bytes(b"7z fake bytes, not a real archive")
    log = QuarantineLog(tmp_path / "quarantine.jsonl")
    records = crawl(tmp_path, quarantine_log=log)
    assert any(r.path.endswith("archive.7z") for r in records)
    entries = log.list_quarantine()
    assert len(entries) == 1
    assert "7z" in entries[0]["reason"]
    assert entries[0]["path"].endswith("archive.7z")
