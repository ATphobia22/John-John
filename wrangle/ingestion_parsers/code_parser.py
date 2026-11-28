"""Code splitters: AST-based for Python, regex/line-based for other languages.

Every chunk is ``{symbol, kind, line_start, line_end, text}`` with 1-based
line numbers and the exact source slice. Python chunks also carry the
docstring under ``"docstring"``.
"""

from __future__ import annotations

import ast
import re
from pathlib import Path
from typing import Optional

PYTHON_EXTS = {".py"}
GENERIC_EXTS = {".ts", ".tsx", ".js", ".jsx", ".mjs", ".cjs", ".cpp", ".cc",
                ".cxx", ".h", ".hpp", ".sh", ".bash", ".swift", ".java", ".go",
                ".rs", ".rb"}

# Language-agnostic symbol patterns for the generic splitter, tried in order.
# Each pattern must capture the symbol name in group 1 (or group "name").
_GENERIC_PATTERNS = [
    # class / interface / struct / enum / trait declarations
    (re.compile(
        r"^\s*(?:export\s+|public\s+|private\s+|protected\s+)?"
        r"(?:abstract\s+)?(?:class|interface|struct|enum|trait)\s+"
        r"(?P<name>[A-Za-z_][\w$]*)"
    ), "class"),
    # function declarations: function name(, func name, fn name, def name
    (re.compile(
        r"^\s*(?:export\s+)?(?:async\s+)?function\s+(?P<name>[A-Za-z_][\w$]*)"
        r"\s*\("
    ), "function"),
    (re.compile(r"^\s*func\s+(?P<name>[A-Za-z_][\w$]*)\s*\("), "function"),
    (re.compile(r"^\s*fn\s+(?P<name>[A-Za-z_][\w$]*)\s*\("), "function"),
    (re.compile(r"^\s*def\s+(?P<name>[A-Za-z_][\w$]*)\s*\("), "function"),
    # const/let/var name = function / arrow function
    (re.compile(
        r"^\s*(?:export\s+)?(?:const|let|var)\s+(?P<name>[A-Za-z_][\w$]*)\s*="
        r"\s*(?:async\s*)?(?:\([^)]*\)|[A-Za-z_][\w$]*)\s*=>"
    ), "function"),
    (re.compile(
        r"^\s*(?:export\s+)?(?:const|let|var)\s+(?P<name>[A-Za-z_][\w$]*)\s*="
        r"\s*(?:async\s*)?function\b"
    ), "function"),
    # methods: name(...) {  (indented, inside a class/object)
    (re.compile(
        r"^\s+(?:public\s+|private\s+|protected\s+|static\s+|async\s+)*"
        r"(?P<name>[A-Za-z_][\w$]*)\s*\([^;]*\)\s*(?:\{|:)"
    ), "method"),
    # shell functions: name() {  /  function name
    (re.compile(r"^\s*(?:function\s+)?(?P<name>[A-Za-z_][\w]*)\s*\(\)\s*\{"),
     "function"),
    # C/C++/Java/Go top-level: type name(args) {
    (re.compile(
        r"^[A-Za-z_][\w<>\[\]\*&]*\s+(?P<name>[A-Za-z_][\w$]*)\s*\([^;]*\)\s*\{"
    ), "function"),
]


def _source_lines(text: str) -> list[str]:
    return text.splitlines()


def _slice(lines: list[str], start: int, end: int) -> str:
    """1-based inclusive line slice."""
    return "\n".join(lines[start - 1:end])


def split_python(text: str) -> list[dict]:
    """Split Python source via ``ast``: module-level + nested defs/classes.

    Returns chunks with qualified symbols (``Class.method``), kinds
    ``function``/``class``/``method``, exact line ranges, source text and
    docstrings. Unparseable source yields one whole-file chunk (kind
    ``"module"``) rather than raising.
    """
    lines = _source_lines(text)
    try:
        tree = ast.parse(text)
    except SyntaxError:
        return [{
            "symbol": "__module__",
            "kind": "module",
            "line_start": 1,
            "line_end": len(lines) or 1,
            "text": text,
            "docstring": None,
        }]
    chunks: list[dict] = []

    def visit(node, prefix: str = "") -> None:
        for child in ast.iter_child_nodes(node):
            if isinstance(child, (ast.FunctionDef, ast.AsyncFunctionDef)):
                symbol = f"{prefix}{child.name}" if prefix else child.name
                kind = "method" if prefix else "function"
                end = child.end_lineno or child.lineno
                chunks.append({
                    "symbol": symbol,
                    "kind": kind,
                    "line_start": child.lineno,
                    "line_end": end,
                    "text": _slice(lines, child.lineno, end),
                    "docstring": ast.get_docstring(child),
                })
            elif isinstance(child, ast.ClassDef):
                symbol = f"{prefix}{child.name}" if prefix else child.name
                end = child.end_lineno or child.lineno
                chunks.append({
                    "symbol": symbol,
                    "kind": "class",
                    "line_start": child.lineno,
                    "line_end": end,
                    "text": _slice(lines, child.lineno, end),
                    "docstring": ast.get_docstring(child),
                })
                visit(child, prefix=f"{symbol}.")
            else:
                visit(child, prefix=prefix)

    visit(tree)
    if not chunks:
        chunks.append({
            "symbol": "__module__",
            "kind": "module",
            "line_start": 1,
            "line_end": len(lines) or 1,
            "text": text,
            "docstring": ast.get_docstring(tree),
        })
    chunks.sort(key=lambda c: (c["line_start"], c["line_end"]))
    return chunks


def _brace_end(lines: list[str], start_idx: int) -> int:
    """0-based index of the line where the brace block opened at/after
    ``start_idx`` closes; falls back to the last line."""
    depth = 0
    seen_open = False
    for i in range(start_idx, len(lines)):
        for ch in lines[i]:
            if ch == "{":
                depth += 1
                seen_open = True
            elif ch == "}":
                depth -= 1
        if seen_open and depth <= 0:
            return i
    return len(lines) - 1


def split_generic(text: str) -> list[dict]:
    """Line-based splitter for JS/TS/C++/shell/Swift/etc.

    Finds symbol declarations with regexes and extends each chunk to the
    end of its brace block (or to the next symbol, whichever comes first).
    Text before the first symbol becomes a ``__preamble__`` chunk; a file
    with no symbols becomes a single ``__module__`` chunk.
    """
    lines = _source_lines(text)
    starts: list[tuple[int, str, str]] = []  # (0-based line, symbol, kind)
    for idx, line in enumerate(lines):
        for pattern, kind in _GENERIC_PATTERNS:
            match = pattern.match(line)
            if match:
                starts.append((idx, match.group("name"), kind))
                break
    if not starts:
        return [{
            "symbol": "__module__",
            "kind": "module",
            "line_start": 1,
            "line_end": len(lines) or 1,
            "text": text,
        }]
    chunks: list[dict] = []
    if starts[0][0] > 0:
        chunks.append({
            "symbol": "__preamble__",
            "kind": "preamble",
            "line_start": 1,
            "line_end": starts[0][0],
            "text": _slice(lines, 1, starts[0][0]),
        })
    for pos, (idx, symbol, kind) in enumerate(starts):
        next_start = starts[pos + 1][0] if pos + 1 < len(starts) else len(lines)
        brace_end = _brace_end(lines, idx)
        end_idx = min(brace_end, next_start - 1)
        if end_idx < idx:
            end_idx = idx
        chunks.append({
            "symbol": symbol,
            "kind": kind,
            "line_start": idx + 1,
            "line_end": end_idx + 1,
            "text": _slice(lines, idx + 1, end_idx + 1),
        })
    return chunks


def parse_code_file(path: str | Path, encoding: str = "utf-8") -> list[dict]:
    """Dispatch on extension: AST split for ``.py``, generic split otherwise."""
    text = Path(path).read_text(encoding=encoding, errors="replace")
    suffix = Path(path).suffix.lower()
    if suffix in PYTHON_EXTS:
        return split_python(text)
    return split_generic(text)


def parse_code(text: str, suffix: str = ".py") -> list[dict]:
    """Split source text directly (``suffix`` selects the splitter)."""
    if suffix.lower() in PYTHON_EXTS:
        return split_python(text)
    return split_generic(text)
