
"""Unit tests for retrieval-augmented generation helpers."""

from types import SimpleNamespace
from unittest.mock import Mock

import pytest

from app.services.rag_service import (
    _cosine_distance,
    retrieve_project_context,
)


def test_cosine_distance_rejects_different_vector_dimensions():
    """Verify vectors with different dimensions are rejected."""
    with pytest.raises(
        ValueError,
        match="Embedding vectors must have the same dimensions",
    ):
        _cosine_distance([1.0, 2.0], [1.0, 2.0, 3.0])


def test_retrieve_project_context_uses_keyword_fallback_on_dimension_mismatch():
    """Verify keyword retrieval is used when vector dimensions do not match."""
    chunk = SimpleNamespace(
        file_path="auth.py",
        symbol="authenticate",
        content="def authenticate_user(): return True",
        embedding=[1.0, 2.0, 3.0],
    )

    db = Mock()
    db.scalars.return_value.all.return_value = [chunk]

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
