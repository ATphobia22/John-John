"""semantic_engine: structure-aware chunking and local TF-IDF embeddings."""

from .chunker import Chunker, chunk_document
from .embeddings import LocalTfidfEmbedder, optional_sentence_transformer_available

__all__ = [
    "Chunker",
    "chunk_document",
    "LocalTfidfEmbedder",
    "optional_sentence_transformer_available",
]
