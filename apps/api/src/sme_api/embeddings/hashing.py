"""Deterministic hashing embedder — zero dependencies, runs anywhere.

Feature-hashing bag-of-words into `dim` buckets with sub-word shingles, TF
weighting, and L2 normalisation. It captures lexical overlap (shared terms →
higher cosine), which is enough for a small curated KB demo and keeps the deploy
tiny. For genuine semantic matching, switch embedding_provider=fastembed.
"""

from __future__ import annotations

import hashlib
import math
import re
from collections import Counter

from .base import Embedder

_TOKEN_RE = re.compile(r"[a-z0-9]+")


def _tokens(text: str) -> list[str]:
    words = _TOKEN_RE.findall(text.lower())
    grams: list[str] = list(words)
    # Character 3-grams add fuzziness (marina ~ marinas) and word-pair bigrams
    # add a little word-order signal.
    for w in words:
        if len(w) > 4:
            grams.extend(w[i : i + 3] for i in range(len(w) - 2))
    grams.extend(f"{a}_{b}" for a, b in zip(words, words[1:], strict=False))
    return grams


def _bucket(token: str, dim: int) -> tuple[int, float]:
    h = hashlib.md5(token.encode()).digest()
    idx = int.from_bytes(h[:4], "big") % dim
    sign = 1.0 if h[4] & 1 else -1.0  # signed hashing reduces collision bias
    return idx, sign


class HashingEmbedder(Embedder):
    name = "hash"

    def __init__(self, dim: int = 384) -> None:
        self.dim = dim

    def embed(self, texts: list[str]) -> list[list[float]]:
        return [self._embed_one(t) for t in texts]

    def _embed_one(self, text: str) -> list[float]:
        vec = [0.0] * self.dim
        counts = Counter(_tokens(text))
        for token, tf in counts.items():
            idx, sign = _bucket(token, self.dim)
            vec[idx] += sign * (1.0 + math.log(tf))
        norm = math.sqrt(sum(v * v for v in vec)) or 1.0
        return [v / norm for v in vec]
