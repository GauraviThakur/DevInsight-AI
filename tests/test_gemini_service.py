
"""Tests for the Gemini API service."""

from types import SimpleNamespace
from unittest.mock import MagicMock

import pytest

from app.services import gemini_service


def create_settings(api_key="test-api-key"):
    """Create mock Gemini settings for tests."""
    return SimpleNamespace(
        gemini_api_key=api_key,
        gemini_model="gemini-test-model",
        gemini_embedding_model="gemini-test-embedding",
        embedding_dimensions=768,
    )


def test_gemini_service_without_api_key():
    """Verify that the service works safely without API credentials."""
    settings = create_settings(api_key=None)

    original_get_settings = gemini_service.get_settings

    try:
        gemini_service.get_settings = lambda: settings

        service = gemini_service.GeminiService()

        assert service.client is None
        assert service.is_configured is False

        with pytest.raises(RuntimeError, match="Gemini is not configured"):
            service.generate("Review this code")

        with pytest.raises(RuntimeError, match="Gemini is not configured"):
            service.embed("Sample code")

    finally:
        gemini_service.get_settings = original_get_settings


def test_gemini_service_initializes_client(monkeypatch):
    """Verify that the Gemini client is initialized with the API key."""
    settings = create_settings()
    mock_client = MagicMock()

    mock_client_factory = MagicMock(return_value=mock_client)

    monkeypatch.setattr(
        gemini_service,
        "get_settings",
        lambda: settings,
    )
    monkeypatch.setattr(
        gemini_service.genai,
        "Client",
        mock_client_factory,
    )

    service = gemini_service.GeminiService()

    mock_client_factory.assert_called_once_with(api_key="test-api-key")
    assert service.client is mock_client
    assert service.is_configured is True


def test_generate_returns_model_response(monkeypatch):
    """Verify that generate returns the text produced by Gemini."""
    settings = create_settings()
    mock_client = MagicMock()

    mock_client.models.generate_content.return_value = SimpleNamespace(
        text="Code review completed."
    )

    monkeypatch.setattr(
        gemini_service,
        "get_settings",
        lambda: settings,
    )
    monkeypatch.setattr(
        gemini_service.genai,
        "Client",
        MagicMock(return_value=mock_client),
    )

    service = gemini_service.GeminiService()

    result = service.generate("Review this code")

    assert result == "Code review completed."

    mock_client.models.generate_content.assert_called_once()


def test_generate_returns_empty_string_when_response_has_no_text(monkeypatch):
    """Verify that an empty response text is handled safely."""
    settings = create_settings()
    mock_client = MagicMock()

    mock_client.models.generate_content.return_value = SimpleNamespace(
        text=None
    )

    monkeypatch.setattr(
        gemini_service,
        "get_settings",
        lambda: settings,
    )
    monkeypatch.setattr(
        gemini_service.genai,
        "Client",
        MagicMock(return_value=mock_client),
    )

    service = gemini_service.GeminiService()

    assert service.generate("Review this code") == ""


def test_embed_returns_embedding_values(monkeypatch):
    """Verify that embed returns the generated vector."""
    settings = create_settings()
    mock_client = MagicMock()

    expected_embedding = [0.1, 0.2, 0.3]

    mock_client.models.embed_content.return_value = SimpleNamespace(
        embeddings=[
            SimpleNamespace(values=expected_embedding)
        ]
    )

    monkeypatch.setattr(
        gemini_service,
        "get_settings",
        lambda: settings,
    )
    monkeypatch.setattr(
        gemini_service.genai,
        "Client",
        MagicMock(return_value=mock_client),
    )

    service = gemini_service.GeminiService()

    result = service.embed("Sample Python code")

    assert result == expected_embedding

    mock_client.models.embed_content.assert_called_once()


def test_embed_rejects_empty_embedding_response(monkeypatch):
    """Verify that an empty embedding response raises a clear error."""
    settings = create_settings()
    mock_client = MagicMock()

    mock_client.models.embed_content.return_value = SimpleNamespace(
        embeddings=[]
    )

    monkeypatch.setattr(
        gemini_service,
        "get_settings",
        lambda: settings,
    )
    monkeypatch.setattr(
        gemini_service.genai,
        "Client",
        MagicMock(return_value=mock_client),
    )

    service = gemini_service.GeminiService()

    with pytest.raises(ValueError, match="No embedding returned"):
        service.embed("Sample Python code")
