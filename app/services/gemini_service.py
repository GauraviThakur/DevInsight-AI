
"""Gemini API adapter for generation and embeddings."""

import logging

from google import genai
from google.genai import types

from app.core.config import get_settings


logger = logging.getLogger(__name__)


class GeminiService:
    """Encapsulate Gemini model calls and handle missing configuration safely."""

    def __init__(self) -> None:
        """Create a Gemini client when an API key is configured."""
        self.settings = get_settings()

        self.client = (
            genai.Client(api_key=self.settings.gemini_api_key)
            if self.settings.gemini_api_key
            else None
        )

    @property
    def is_configured(self) -> bool:
        """Return whether Gemini credentials are available."""
        return self.client is not None

    def generate(self, prompt: str) -> str:
        """Generate text from Gemini and return the model response."""
        if not self.client:
            raise RuntimeError(
                "Gemini is not configured. Add GEMINI_API_KEY to your .env file."
            )

        response = self.client.models.generate_content(
            model=self.settings.gemini_model,
            contents=prompt,
            config=types.GenerateContentConfig(temperature=0.2),
        )

        return response.text or ""

    def embed(self, text: str) -> list[float]:
        """Create a vector embedding for the supplied text."""
        if not self.client:
            raise RuntimeError(
                "Gemini is not configured. Add GEMINI_API_KEY to your .env file."
            )

        result = self.client.models.embed_content(
            model=self.settings.gemini_embedding_model,
            contents=text,
            config=types.EmbedContentConfig(
                output_dimensionality=self.settings.embedding_dimensions
            ),
        )

        if not result.embeddings:
            logger.error("Gemini returned an empty embedding response.")
            raise ValueError("No embedding returned by Gemini.")

        values = result.embeddings[0].values

        if not values:
            logger.error("Gemini returned an embedding without vector values.")
            raise ValueError("No embedding values returned by Gemini.")

        return list(values)
