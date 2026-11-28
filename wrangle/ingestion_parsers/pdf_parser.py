"""Layout-aware PDF extraction.

Primary: PyMuPDF (fitz) for text blocks, fonts and bboxes. Tables come from
pdfplumber. pypdf is the fallback when PyMuPDF cannot open the file.
A page with no extractable text is treated as scanned/image-only: OCR via
the ``tesseract`` binary when present, otherwise the page is marked
``ocr_needed=True`` and quarantine-logged -- text is never invented.
"""

from __future__ import annotations

import shutil
import subprocess
import tempfile
from pathlib import Path
from typing import Any, Optional

from data_wrangling.quarantine import QuarantineLog, get_default_log

from .crawler import sha256_hex

_HEADING_SIZE_L1 = 18.0
_HEADING_SIZE_L2 = 14.0
_HEADING_SIZE_L3 = 11.0


def _heading_level(size: float, bold: bool, text: str) -> int:
    if size >= _HEADING_SIZE_L1:
        return 1
    if size >= _HEADING_SIZE_L2:
        return 2
    if size >= _HEADING_SIZE_L3 and bold and len(text) <= 120:
        return 3
    return 0


def _blocks_from_fitz_page(page) -> tuple[list[dict], str]:
    """Extract prose/heading/figure blocks from one fitz page."""
    blocks: list[dict] = []
    page_dict = page.get_text("dict")
    for block in page_dict.get("blocks", []):
        if block.get("type") != 0:  # 0 = text block; 1 = image block
            if block.get("type") == 1:
                x0, y0, x1, y1 = block.get("bbox", [0, 0, 0, 0])
                blocks.append({
                    "kind": "figure",
                    "text": "",
                    "bbox": [float(x0), float(y0), float(x1), float(y1)],
                    "heading_level": None,
                })
            continue
        lines_text: list[str] = []
        max_size = 0.0
        any_bold = False
        for line in block.get("lines", []):
            for span in line.get("spans", []):
                span_text = span.get("text", "")
                if span_text:
                    lines_text.append(span_text)
                max_size = max(max_size, float(span.get("size", 0)))
                if "bold" in span.get("font", "").lower():
                    any_bold = True
        text = " ".join(lines_text).strip()
        if not text:
            continue
        x0, y0, x1, y1 = block.get("bbox", [0, 0, 0, 0])
        level = _heading_level(max_size, any_bold, text)
        blocks.append({
            "kind": "heading" if level else "prose",
            "text": text,
            "bbox": [float(x0), float(y0), float(x1), float(y1)],
            "heading_level": level if level else None,
        })
    full_text = "\n".join(b["text"] for b in blocks if b["text"])
    return blocks, full_text


def _tables_from_pdfplumber(path: str, page_no: int) -> list[list[list]]:
    """Extract tables for one page via pdfplumber; [] on any failure."""
    try:
        import pdfplumber
        with pdfplumber.open(path) as pdf:
            if page_no >= len(pdf.pages):
                return []
            raw = pdf.pages[page_no].extract_tables() or []
            return [
                [[cell if cell is not None else "" for cell in row] for row in table]
                for table in raw
            ]
    except Exception:
        return []


def _ocr_page(page, page_no: int) -> Optional[str]:
    """OCR one fitz page with the tesseract binary; None if unavailable/fails."""
    tesseract = shutil.which("tesseract")
    if tesseract is None:
        return None
    try:
        pix = page.get_pixmap(dpi=300)
        with tempfile.NamedTemporaryFile(suffix=".png", delete=False) as tmp:
            pix.save(tmp.name)
            tmp_path = tmp.name
        try:
            result = subprocess.run(
                [tesseract, tmp_path, "stdout", "--psm", "6"],
                capture_output=True, text=True, timeout=120,
            )
        finally:
            Path(tmp_path).unlink(missing_ok=True)
        if result.returncode != 0:
            return None
        return result.stdout.strip() or None
    except Exception:
        return None


def _parse_with_fitz(
    path: str, data: bytes, quarantine: QuarantineLog
) -> dict:
    import fitz

    doc = fitz.open(path)
    title = ""
    try:
        title = (doc.metadata or {}).get("title") or ""
    except Exception:
        title = ""
    pages: list[dict] = []
    full_text_parts: list[str] = []
    for page_no, page in enumerate(doc):
        blocks, page_text = _blocks_from_fitz_page(page)
        tables = _tables_from_pdfplumber(path, page_no)
        for table in tables:
            if table:
                flat = " | ".join(
                    " | ".join(str(c) for c in row) for row in table
                )
                x0, y0, x1, y1 = 0.0, 0.0, float(page.rect.width), float(page.rect.height)
                blocks.append({
                    "kind": "table",
                    "text": flat,
                    "bbox": [x0, y0, x1, y1],
                    "heading_level": None,
                })
        ocr_needed = False
        if not page_text.strip() and not tables:
            ocr_text = _ocr_page(page, page_no)
            if ocr_text:
                blocks.append({
                    "kind": "prose",
                    "text": ocr_text,
                    "bbox": [0.0, 0.0, float(page.rect.width), float(page.rect.height)],
                    "heading_level": None,
                })
                page_text = ocr_text
            else:
                ocr_needed = True
                quarantine.log(
                    path,
                    reason=f"page {page_no + 1}: scanned/image-only, no OCR binary "
                           "(tesseract not found) -- text not extracted",
                    sha256=sha256_hex(data),
                )
        if page_text.strip():
            full_text_parts.append(page_text)
        pages.append({
            "page_no": page_no + 1,
            "blocks": blocks,
            "tables": tables,
            "text": page_text,
            "ocr_needed": ocr_needed,
        })
    doc.close()
    return {
        "source_path": path,
        "sha256": sha256_hex(data),
        "title": title,
        "pages": pages,
        "text": "\n".join(full_text_parts),
    }


def _parse_with_pypdf(path: str, data: bytes) -> dict:
    """Fallback: whole-page prose blocks only, no layout or tables."""
    from pypdf import PdfReader

    reader = PdfReader(path)
    title = ""
    try:
        title = (reader.metadata.title or "") if reader.metadata else ""
    except Exception:
        title = ""
    pages: list[dict] = []
    full_text_parts: list[str] = []
    for page_no, page in enumerate(reader.pages):
        try:
            text = page.extract_text() or ""
        except Exception:
            text = ""
        blocks = []
        if text.strip():
            blocks.append({
                "kind": "prose",
                "text": text.strip(),
                "bbox": [0.0, 0.0, 0.0, 0.0],
                "heading_level": None,
            })
            full_text_parts.append(text.strip())
        pages.append({
            "page_no": page_no + 1,
            "blocks": blocks,
            "tables": [],
            "text": text.strip(),
            "ocr_needed": False,
        })
    return {
        "source_path": path,
        "sha256": sha256_hex(data),
        "title": title,
        "pages": pages,
        "text": "\n".join(full_text_parts),
    }


def parse_pdf(
    path: str | Path,
    quarantine_log: Optional[QuarantineLog] = None,
) -> dict:
    """Parse a PDF into a Document dict.

    ``{source_path, sha256, title, pages: [{page_no, blocks: [{kind:
    prose|heading|table|figure, text, bbox, heading_level}], tables,
    text, ocr_needed}], text}``

    A corrupt/unreadable file is quarantine-logged and returns a Document
    with ``"error"`` set and no pages -- it never raises and never invents
    text.
    """
    path_str = str(path)
    quarantine = quarantine_log if quarantine_log is not None else get_default_log()
    try:
        data = Path(path_str).read_bytes()
    except OSError as exc:
        quarantine.log(path_str, reason=f"unreadable PDF file: {exc}")
        return {
            "source_path": path_str, "sha256": "", "title": "",
            "pages": [], "text": "", "error": f"unreadable file: {exc}",
        }
    try:
        return _parse_with_fitz(path_str, data, quarantine)
    except Exception as fitz_exc:
        try:
            return _parse_with_pypdf(path_str, data)
        except Exception as exc:
            quarantine.log(
                path_str,
                reason=f"unparseable PDF (fitz: {fitz_exc}; pypdf: {exc})",
                sha256=sha256_hex(data),
            )
            return {
                "source_path": path_str,
                "sha256": sha256_hex(data),
                "title": "",
                "pages": [],
                "text": "",
                "error": f"unparseable PDF: {exc}",
            }
