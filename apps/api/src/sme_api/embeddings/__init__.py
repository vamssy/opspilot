"""Embeddings factory — resolves the configured provider."""

from __future__ import annotations

from functools import lru_cache

from ..config import get_settings
from .base import Embedder
from .hashing import HashingEmbedder

__all__ = ["Embedder", "get_embedder"]


@lru_cache
def get_embedder() -> Embedder:
    s = get_settings()
    if s.embedding_provider == "fastembed":
        from .fastembed_client import FastEmbedEmbedder

        return FastEmbedEmbedder(model=s.embedding_model, dim=s.embedding_dim)
    return HashingEmbedder(dim=s.embedding_dim)
