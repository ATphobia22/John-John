"""Markdown / plain-text parser producing heading-path sections."""

from __future__ import annotations

import re
from pathlib import Path
from typing import Optional

from data_wrangling.cleaning import detect_encoding, fix_text

_HEADING_RE = re.compile(r"^(#{1,6})\s+(.*?)\s*$")
_SETEXT_H1_RE = re.compile(r"^=+\s*$")
_SETEXT_H2_RE = re.compile(r"^-+\s*$")


def parse_text(text: str, source: str = "") -> list[dict]:
    """Split ``text`` into heading-path sections.

    Returns ``[{heading_path: [...], level: int, text: str, line_start: int,
    line_end: int}]`` with 1-based line numbers. Text before the first
    heading gets ``heading_path=[]`` and ``level=0``. Supports ATX
    (``#``) and Setext (``===``/``---``) Markdown headings; plain text
    without headings yields a single level-0 section.
    """
    lines = text.splitlines()
    sections: list[dict] = []
    # Each open section: {"heading_path", "level", "lines": [...], "line_start"}
    current: Optional[dict] = None
    heading_stack: list[tuple[int, str]] = []

    def close_section(end_line: int) -> None:
        nonlocal current
        if current is None:
            return
        body = "\n".join(current["lines"]).strip()
        sections.append({
            "heading_path": list(current["heading_path"]),
            "level": current["level"],
            "text": body,
            "line_start": current["line_start"],
            "line_end": end_line,
        })
        current = None

    def open_section(path: list[str], level: int, line_no: int) -> None:
        nonlocal current
        current = {
            "heading_path": path,
            "level": level,
            "lines": [],
            "line_start": line_no,
        }

    open_section([], 0, 1)
    i = 0
    while i < len(lines):
        line = lines[i]
        line_no = i + 1
        match = _HEADING_RE.match(line)
        setext_level = 0
        setext_title: Optional[str] = None
        if not match and i + 1 < len(lines) and current is not None:
            nxt = lines[i + 1]
            prev = lines[i]
            if prev.strip() and _SETEXT_H1_RE.match(nxt):
                setext_level, setext_title = 1, prev.strip()
            elif prev.strip() and _SETEXT_H2_RE.match(nxt):
                setext_level, setext_title = 2, prev.strip()
        if match or setext_level:
            if setext_level:
                level, title = setext_level, setext_title or ""
                # The title line itself was already appended to the section
                # body; drop it and consume the underline line.
                if current is not None and current["lines"]:
                    current["lines"].pop()
                i += 1  # skip underline
            else:
                level = len(match.group(1))
                title = match.group(2).strip()
            close_section(line_no - 1)
            while heading_stack and heading_stack[-1][0] >= level:
                heading_stack.pop()
            heading_stack.append((level, title))
            path = [t for _, t in heading_stack]
            open_section(path, level, line_no)
            i += 1
            continue
        if current is None:
            open_section([], 0, line_no)
        current["lines"].append(line)
        i += 1
    close_section(len(lines))
    return [s for s in sections if s["text"] or s["heading_path"]]


def parse_text_file(path: str | Path, encoding: Optional[str] = None) -> list[dict]:
    """Read a text/markdown file (encoding auto-detected) and parse sections."""
    raw = Path(path).read_bytes()
    text = fix_text(raw, encoding=encoding or detect_encoding(raw))
    return parse_text(text, source=str(path))
