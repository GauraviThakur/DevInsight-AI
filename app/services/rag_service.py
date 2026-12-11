
"""Retrieval-augmented generation helpers for indexed source code."""

import math

from sqlalchemy import select
from sqlalchemy.orm import Session

from app.models.entities import CodeChunk
from app.services.gemini_service import GeminiService


def retrieve_project_context(
    db: Session,
    project_id: int,
    query: str,
    gemini: GeminiService,
    limit: int = 5,
) -> list[dict]:
    """Retrieve relevant code chunks using vector similarity when possible.

    If embeddings are unavailable, a bounded keyword fallback is used.
    """
    statement = select(CodeChunk).where(CodeChunk.project_id == project_id)
    chunks = list(db.scalars(statement).all())

    if not chunks:
        return []

    if gemini.is_configured:
        try:
            query_vector = gemini.embed(query)
            embedded = [
                chunk for chunk in chunks
                if chunk.embedding is not None
            ]

            if embedded:
                embedded.sort(
                    key=lambda chunk: _cosine_distance(
                        chunk.embedding,
                        query_vector,
                    )
                )
                return [_serialize(chunk) for chunk in embedded[:limit]]

        except Exception:
            pass

    terms = {
        term.lower()
        for term in query.split()
        if len(term) > 2
    }

    ranked = sorted(
        chunks,
        key=lambda chunk: sum(
            term in (chunk.content + " " + chunk.file_path).lower()
            for term in terms
        ),
        reverse=True,
    )

    return [_serialize(chunk) for chunk in ranked[:limit]]


def _cosine_distance(
    left: list[float],
    right: list[float],
) -> float:
    """Calculate cosine distance for equal-length embedding vectors."""
    if len(left) != len(right):
        raise ValueError(
            "Embedding vectors must have the same dimensions."
        )

    dot = sum(a * b for a, b in zip(left, right))
    left_norm = math.sqrt(sum(a * a for a in left))
    right_norm = math.sqrt(sum(b * b for b in right))

    if not left_norm or not right_norm:
        return 1.0

    return 1.0 - dot / (left_norm * right_norm)


def _serialize(chunk: CodeChunk) -> dict:
    """Convert a code chunk into a safe reference payload."""
    return {
        "file_path": chunk.file_path,
        "symbol": chunk.symbol,
        "content": chunk.content[:5000],
    }
