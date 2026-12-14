
"""Retrieval-augmented generation helpers for indexed source code."""

import math
import re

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

    If embeddings are unavailable or vector retrieval fails, a bounded
    keyword fallback returns only chunks containing matching search terms.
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

                return [
                    _serialize(chunk)
                    for chunk in embedded[:limit]
                ]

        except (ValueError, TypeError, ArithmeticError):
            pass
        except Exception:
            pass

    query_terms = _extract_search_terms(query)

    if not query_terms:
        return []

    ranked_chunks = []

    for chunk in chunks:
        searchable_text = " ".join(
            [
                chunk.content or "",
                chunk.file_path or "",
                chunk.symbol or "",
            ]
        )

        chunk_terms = _extract_search_terms(searchable_text)
        matching_terms = query_terms.intersection(chunk_terms)

        if matching_terms:
            ranked_chunks.append((len(matching_terms), chunk))

    ranked_chunks.sort(
        key=lambda item: item[0],
        reverse=True,
    )

    return [
        _serialize(chunk)
        for _, chunk in ranked_chunks[:limit]
    ]


def _extract_search_terms(text: str) -> set[str]:
    """Extract normalized whole-word search terms from text."""
    return {
        term
        for term in re.findall(r"[a-z0-9]+", text.casefold())
        if len(term) > 2
    }


def _cosine_distance(
    left: list[float],
    right: list[float],
) -> float:
    """Calculate cosine distance for equal-length finite embedding vectors."""
    if len(left) != len(right):
        raise ValueError(
            "Embedding vectors must have the same dimensions."
        )

    if not all(
        math.isfinite(value)
        for value in (*left, *right)
    ):
        raise ValueError(
            "Embedding vectors must contain only finite values."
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
