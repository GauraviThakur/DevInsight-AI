
"""Unit tests for retrieval-augmented generation helpers."""

from types import SimpleNamespace
from unittest.mock import Mock

import pytest

from app.services.rag_service import (
    _cosine_distance,
    retrieve_project_context,
)


def create_chunk(
    file_path: str,
    symbol: str,
    content: str,
    embedding: list[float] | None = None,
):
    """Create a lightweight code chunk for testing."""

    return SimpleNamespace(
        file_path=file_path,
        symbol=symbol,
        content=content,
        embedding=embedding,
    )


def create_database_mock(chunks: list):
    """Create a database mock that returns the supplied chunks."""

    db = Mock()
    db.scalars.return_value.all.return_value = chunks
    return db


def test_cosine_distance_rejects_different_vector_dimensions():
    """Verify vectors with different dimensions are rejected."""

    with pytest.raises(
        ValueError,
        match="Embedding vectors must have the same dimensions",
    ):
        _cosine_distance([1.0, 2.0], [1.0, 2.0, 3.0])


def test_retrieve_project_context_uses_keyword_fallback_on_dimension_mismatch():
    """Verify keyword retrieval is used when vector dimensions do not match."""

    chunk = create_chunk(
        file_path="auth.py",
        symbol="authenticate",
        content="def authenticate_user(): return True",
        embedding=[1.0, 2.0, 3.0],
    )

    db = create_database_mock([chunk])

    gemini = Mock()
    gemini.is_configured = True
    gemini.embed.return_value = [1.0, 2.0]

    result = retrieve_project_context(
        db=db,
        project_id=1,
        query="authenticate user",
        gemini=gemini,
    )

    assert len(result) == 1
    assert result[0]["file_path"] == "auth.py"
    assert result[0]["symbol"] == "authenticate"


def test_retrieve_project_context_returns_empty_when_no_chunks_exist():
    """Verify empty projects return no retrieval results."""

    db = create_database_mock([])

    gemini = Mock()
    gemini.is_configured = False

    result = retrieve_project_context(
        db=db,
        project_id=1,
        query="authentication",
        gemini=gemini,
    )

    assert result == []


def test_keyword_fallback_excludes_unrelated_chunks():
    """Verify chunks without matching query terms are excluded."""

    chunks = [
        create_chunk(
            "auth.py",
            "authenticate_user",
            "def authenticate_user(): pass",
        ),
        create_chunk(
            "database.py",
            "connect_database",
            "def connect_database(): pass",
        ),
    ]

    db = create_database_mock(chunks)

    gemini = Mock()
    gemini.is_configured = False

    result = retrieve_project_context(
        db=db,
        project_id=1,
        query="payment processing",
        gemini=gemini,
    )

    assert result == []


def test_keyword_fallback_returns_only_matching_chunks():
    """Verify keyword fallback excludes unrelated repository files."""

    chunks = [
        create_chunk(
            "auth.py",
            "authenticate_user",
            "def authenticate_user(): pass",
        ),
        create_chunk(
            "database.py",
            "connect_database",
            "def connect_database(): pass",
        ),
    ]

    db = create_database_mock(chunks)

    gemini = Mock()
    gemini.is_configured = False

    result = retrieve_project_context(
        db=db,
        project_id=1,
        query="authenticate user",
        gemini=gemini,
    )

    assert len(result) == 1
    assert result[0]["file_path"] == "auth.py"


def test_keyword_fallback_does_not_match_partial_words():
    """Verify partial-word matches do not produce irrelevant results."""

    chunks = [
        create_chunk(
            "services.py",
            "authentication",
            "def authentication_service(): pass",
        ),
    ]

    db = create_database_mock(chunks)

    gemini = Mock()
    gemini.is_configured = False

    result = retrieve_project_context(
        db=db,
        project_id=1,
        query="auth",
        gemini=gemini,
    )

    assert result == []


def test_cosine_distance_returns_one_for_zero_vectors():
    """Verify zero vectors have maximum cosine distance."""

    assert _cosine_distance(
        [0.0, 0.0],
        [1.0, 2.0],
    ) == 1.0


def test_cosine_distance_rejects_non_finite_values():
    """Verify invalid numeric values are rejected."""

    with pytest.raises(ValueError):
        _cosine_distance(
            [1.0, float("nan")],
            [1.0, 2.0],
        )


def test_vector_retrieval_returns_chunks_in_similarity_order():
    """Verify the closest vector is returned first."""

    chunks = [
        create_chunk(
            "database.py",
            "connect_database",
            "Database connection",
            embedding=[0.0, 1.0],
        ),
        create_chunk(
            "auth.py",
            "authenticate_user",
            "User authentication",
            embedding=[1.0, 0.0],
        ),
    ]

    db = create_database_mock(chunks)

    gemini = Mock()
    gemini.is_configured = True
    gemini.embed.return_value = [1.0, 0.0]

    result = retrieve_project_context(
        db=db,
        project_id=1,
        query="authenticate user",
        gemini=gemini,
    )

    assert result[0]["file_path"] == "auth.py"
    assert result[1]["file_path"] == "database.py"


def test_vector_retrieval_falls_back_when_query_embedding_is_empty():
    """Verify empty query embeddings trigger keyword fallback."""

    chunk = create_chunk(
        "auth.py",
        "authenticate_user",
        "def authenticate_user(): pass",
        embedding=[1.0, 0.0],
    )

    db = create_database_mock([chunk])

    gemini = Mock()
    gemini.is_configured = True
    gemini.embed.return_value = []

    result = retrieve_project_context(
        db=db,
        project_id=1,
        query="authenticate user",
        gemini=gemini,
    )

    assert len(result) == 1
    assert result[0]["file_path"] == "auth.py"


def test_vector_retrieval_respects_limit():
    """Verify vector retrieval returns no more than the requested limit."""

    chunks = [
        create_chunk(
            f"file_{index}.py",
            f"function_{index}",
            f"def function_{index}(): pass",
            embedding=[1.0, float(index)],
        )
        for index in range(3)
    ]

    db = create_database_mock(chunks)

    gemini = Mock()
    gemini.is_configured = True
    gemini.embed.return_value = [1.0, 0.0]

    result = retrieve_project_context(
        db=db,
        project_id=1,
        query="function",
        gemini=gemini,
        limit=2,
    )

    assert len(result) == 2
