"""hybrid_search: RRF fusion of dense (TF-IDF cosine) and FTS5 search."""

from .search import hybrid_search, keyword_search, make_citation, vector_search

__all__ = ["hybrid_search", "keyword_search", "vector_search", "make_citation"]
