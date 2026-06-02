"""Embeddings provider abstraction (Sprint 5 RAG).

Like the LLM layer, the system depends only on this interface. The default is a
zero-dependency deterministic hashing embedder so RAG runs free and deploys light
(no model download); fastembed is an opt-in upgrade for real semantic quality.
All providers emit the same fixed dimension so the pgvector column never changes.
"""

from __future__ import annotations

import abc


class Embedder(abc.ABC):
    name: str = "base"
    dim: int = 384

    @abc.abstractmethod
    def embed(self, texts: list[str]) -> list[list[float]]:
        """Embed a batch of texts into unit-normalised vectors of length `dim`."""

    def embed_one(self, text: str) -> list[float]:
        return self.embed([text])[0]
