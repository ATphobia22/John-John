"""Ingestion parsers: crawler, PDF, text, code, tabular."""

from .code_parser import parse_code, parse_code_file, split_generic, split_python
from .crawler import (
    FileRecord,
    crawl,
    find_exact_duplicates,
    find_near_duplicates,
    jaccard_estimate,
    minhash_signature,
    normalize_text,
)
from .pdf_parser import parse_pdf
from .tabular import normalize_csv, normalize_json, normalize_tabular
from .text_parser import parse_text, parse_text_file

__all__ = [
    "FileRecord",
    "crawl",
    "find_exact_duplicates",
    "find_near_duplicates",
    "jaccard_estimate",
    "minhash_signature",
    "normalize_text",
    "parse_pdf",
    "parse_text",
    "parse_text_file",
    "parse_code",
    "parse_code_file",
    "split_generic",
    "split_python",
    "normalize_csv",
    "normalize_json",
    "normalize_tabular",
]
