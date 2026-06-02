"""KB ingestion: chunk → embed → store (PRD Sprint 5).

A small, dependency-free chunker (split on blank lines, then pack paragraphs up to
a target character budget) keeps related sentences together. Embeddings come from
the configured provider; vectors land in pgvector for cosine retrieval.
"""

from __future__ import annotations

from dataclasses import dataclass

from sqlalchemy.ext.asyncio import AsyncSession

from ..embeddings import get_embedder
from ..repositories import kb as kb_repo

TARGET_CHARS = 600


@dataclass
class Document:
    namespace: str  # pricing | policy | faq | inventory
    source: str
    text: str


def chunk_text(text: str, target_chars: int = TARGET_CHARS) -> list[str]:
    paragraphs = [p.strip() for p in text.split("\n\n") if p.strip()]
    chunks: list[str] = []
    buf = ""
    for p in paragraphs:
        if buf and len(buf) + len(p) + 2 > target_chars:
            chunks.append(buf)
            buf = p
        else:
            buf = f"{buf}\n\n{p}" if buf else p
    if buf:
        chunks.append(buf)
    return chunks


async def ingest(session: AsyncSession, docs: list[Document], *, replace: bool = True) -> int:
    """Ingest documents into the KB. Returns the number of chunks stored."""
    embedder = get_embedder()
    if replace:
        await kb_repo.clear(session)

    pending: list[tuple[str, str, int, str]] = []
    for doc in docs:
        for i, chunk in enumerate(chunk_text(doc.text)):
            pending.append((doc.namespace, doc.source, i, chunk))

    # Batch-embed all chunk texts.
    vectors = embedder.embed([c[3] for c in pending])
    for (namespace, source, idx, text), vec in zip(pending, vectors, strict=True):
        await kb_repo.add_chunk(
            session,
            namespace=namespace,
            source=source,
            chunk_index=idx,
            text=text,
            embedding=vec,
        )
    await session.flush()
    return len(pending)
