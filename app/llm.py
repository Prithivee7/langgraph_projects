"""Reusable Gemini content-generation service."""
import asyncio
from typing import TypeVar

import structlog
from google import genai
from google.genai import types
from pydantic import BaseModel
from tenacity import retry, retry_if_exception_type, stop_after_attempt, wait_exponential

from app.config import Settings

T = TypeVar("T", bound=BaseModel)
log = structlog.get_logger()


class ContentGenerationService:
    """The only component that initializes or calls Gemini."""

    def __init__(self, settings: Settings) -> None:
        self.settings = settings
        self.client = genai.Client(api_key=settings.gemini_api_key)

    @retry(stop=stop_after_attempt(3), wait=wait_exponential(min=1, max=8), retry=retry_if_exception_type((TimeoutError, ConnectionError)))
    async def generate_structured(self, prompt: str, schema: type[T]) -> T:
        """Generate and validate a schema-constrained Gemini response."""
        log.info("llm_call", model=self.settings.gemini_model, schema=schema.__name__)
        response = await asyncio.wait_for(
            self.client.aio.models.generate_content(
                model=self.settings.gemini_model,
                contents=prompt,
                config=types.GenerateContentConfig(
                    temperature=self.settings.gemini_temperature,
                    max_output_tokens=self.settings.gemini_max_output_tokens,
                    response_mime_type="application/json",
                    response_schema=schema,
                ),
            ),
            timeout=self.settings.llm_timeout_seconds,
        )
        if not response.text:
            raise ValueError("Gemini returned an empty response")
        return schema.model_validate_json(response.text)

