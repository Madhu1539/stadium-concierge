"""
Gemini LLM client — wrapper around the Google Gen AI SDK.

Uses the async interface (client.aio.models.*) so FastAPI's event loop
is never blocked during network I/O, plus exponential-backoff retry for
transient 429 / 503 errors.
"""

import asyncio
import logging
from collections.abc import AsyncIterator

from google import genai
from google.genai import types
from google.genai.errors import APIError, ClientError

from app.config import settings

logger = logging.getLogger(__name__)

# ── Retry configuration ───────────────────────────────────────────────────────
_RETRYABLE_CODES = {429, 503}   # Rate-limit / service-unavailable
_RETRY_BASE_DELAY = 2.0         # seconds
_MAX_RETRIES = 3


class LLMClient:
    """Reusable async Gemini API wrapper for the concierge and advisory services."""

    def __init__(self):
        self.client = genai.Client(api_key=settings.gemini_api_key)
        self.model = settings.llm_model
        logger.info(f"LLMClient initialised — model={self.model}")

    # ── Helpers ───────────────────────────────────────────────────────────────

    @staticmethod
    def _build_contents(messages: list[dict]) -> list[types.Content]:
        """Convert [{role, content}] message history to Gemini Content objects."""
        contents = []
        for msg in messages:
            role = "user" if msg["role"] == "user" else "model"
            contents.append(types.Content(
                role=role,
                parts=[types.Part(text=msg["content"])],
            ))
        return contents

    @staticmethod
    def _mock_fallback() -> str:
        return (
            "Hello! This is a demo response from the MetLife Stadium AI Concierge. "
            "To enable live AI answers, add a valid `GEMINI_API_KEY` to your `.env` file."
        )

    # ── Streaming generation ──────────────────────────────────────────────────

    async def generate_stream(
        self,
        system_prompt: str,
        messages: list[dict],
        max_tokens: int | None = None,
    ) -> AsyncIterator[str]:
        """
        Stream a response from Gemini, yielding text chunks as they arrive.

        Uses client.aio.models.generate_content_stream() so the asyncio
        event loop is never blocked.  Falls back to a mock response when
        no API key is configured, or yields an error token on hard failure.
        """
        max_tokens = max_tokens or settings.llm_max_tokens

        if not settings.gemini_api_key:
            logger.warning("No GEMINI_API_KEY — returning mock stream response.")
            for word in self._mock_fallback().split(" "):
                yield word + " "
                await asyncio.sleep(0.02)
            return

        contents = self._build_contents(messages)
        config = types.GenerateContentConfig(
            system_instruction=system_prompt,
            max_output_tokens=max_tokens,
            temperature=0.3,
        )

        for attempt in range(1, _MAX_RETRIES + 1):
            try:
                logger.debug(
                    f"[generate_stream] attempt={attempt} model={self.model} "
                    f"messages={len(messages)} max_tokens={max_tokens}"
                )
                chunk = None
                async for chunk in await self.client.aio.models.generate_content_stream(
                    model=self.model,
                    contents=contents,
                    config=config,
                ):
                    if chunk.text:
                        yield chunk.text

                # Log token usage from the final chunk
                if chunk and hasattr(chunk, "usage_metadata") and chunk.usage_metadata:
                    um = chunk.usage_metadata
                    logger.info(
                        f"[generate_stream] done — input={um.prompt_token_count} "
                        f"output={um.candidates_token_count} model={self.model}"
                    )
                return  # success — exit retry loop

            except APIError as e:
                status_code = getattr(e, "code", None) or (
                    e.args[0] if e.args and isinstance(e.args[0], int) else 0
                )
                # Try to extract numeric code from the error message string
                msg = str(e)
                if "429" in msg:
                    status_code = 429
                elif "503" in msg:
                    status_code = 503
                elif "404" in msg:
                    status_code = 404

                if status_code in _RETRYABLE_CODES and attempt < _MAX_RETRIES:
                    delay = _RETRY_BASE_DELAY * (2 ** (attempt - 1))
                    logger.warning(
                        f"[generate_stream] HTTP {status_code} on attempt {attempt}. "
                        f"Retrying in {delay}s… Error: {e}"
                    )
                    await asyncio.sleep(delay)
                    continue

                # Non-retryable or exhausted retries
                logger.error(
                    f"[generate_stream] Gemini API error (attempt={attempt}, "
                    f"model={self.model}): {type(e).__name__}: {e}",
                    exc_info=True,
                )
                if status_code == 404:
                    yield (
                        f"\n\n⚠️ **AI Concierge Unavailable** — model `{self.model}` "
                        "is not available. Please update `LLM_MODEL` in your `.env` file."
                    )
                elif status_code == 429:
                    yield (
                        "\n\n⚠️ **AI Concierge Unavailable** — API rate limit exceeded. "
                        "Please wait a moment and try again."
                    )
                else:
                    yield (
                        "\n\n⚠️ **AI Concierge Unavailable** — the Gemini API returned an error "
                        f"({type(e).__name__}). Please try again in a moment."
                    )
                return

            except Exception as e:
                logger.error(
                    f"[generate_stream] Unexpected error (attempt={attempt}, "
                    f"model={self.model}): {type(e).__name__}: {e}",
                    exc_info=True,
                )
                yield (
                    "\n\n⚠️ **AI Concierge Unavailable** — an unexpected error occurred. "
                    "Please try again."
                )
                return

    # ── Non-streaming generation ──────────────────────────────────────────────

    async def generate(
        self,
        system_prompt: str,
        messages: list[dict],
        max_tokens: int | None = None,
    ) -> str:
        """
        Non-streaming completion — returns the full response text.

        Uses client.aio.models.generate_content() so the event loop is
        never blocked.
        """
        max_tokens = max_tokens or settings.llm_max_tokens

        if not settings.gemini_api_key:
            logger.warning("No GEMINI_API_KEY — returning mock non-stream response.")
            return (
                "**Severity:** YELLOW\n\n"
                "**Affected Zones:** Gate A (North), Lower Concourse\n\n"
                "**Current Situation:** Elevated crowd density detected around Gate A.\n\n"
                "**Recommended Actions:**\n"
                "- Open secondary express lanes at Gate A.\n"
                "- Redirect incoming ticket holders to Gate B if applicable.\n"
                "- Dispatch mobile guest services to assist with ticket scanning.\n\n"
                "**Plain-English Summary:** Elevated crowd density at Gate A. "
                "Open express lanes and advise fans to use Gate B.\n\n"
                "> *Demo mode — add a GEMINI_API_KEY for live advisory generation.*"
            )

        contents = self._build_contents(messages)
        config = types.GenerateContentConfig(
            system_instruction=system_prompt,
            max_output_tokens=max_tokens,
            temperature=0.3,
        )

        for attempt in range(1, _MAX_RETRIES + 1):
            try:
                logger.debug(
                    f"[generate] attempt={attempt} model={self.model} "
                    f"messages={len(messages)} max_tokens={max_tokens}"
                )
                response = await self.client.aio.models.generate_content(
                    model=self.model,
                    contents=contents,
                    config=config,
                )

                text = response.text or ""
                if hasattr(response, "usage_metadata") and response.usage_metadata:
                    um = response.usage_metadata
                    logger.info(
                        f"[generate] done — input={um.prompt_token_count} "
                        f"output={um.candidates_token_count} model={self.model}"
                    )
                return text

            except APIError as e:
                msg = str(e)
                status_code = (
                    429 if "429" in msg
                    else 503 if "503" in msg
                    else 404 if "404" in msg
                    else 0
                )

                if status_code in _RETRYABLE_CODES and attempt < _MAX_RETRIES:
                    delay = _RETRY_BASE_DELAY * (2 ** (attempt - 1))
                    logger.warning(
                        f"[generate] HTTP {status_code} on attempt {attempt}. "
                        f"Retrying in {delay}s… Error: {e}"
                    )
                    await asyncio.sleep(delay)
                    continue

                logger.error(
                    f"[generate] Gemini API error (attempt={attempt}, "
                    f"model={self.model}): {type(e).__name__}: {e}",
                    exc_info=True,
                )
                if status_code == 404:
                    return (
                        f"**Notice:** Model `{self.model}` is not available. "
                        "Please update `LLM_MODEL` in your `.env` file."
                    )
                return (
                    f"**Notice:** The AI advisory service returned an error ({type(e).__name__}). "
                    "Please try again shortly."
                )

            except Exception as e:
                logger.error(
                    f"[generate] Unexpected error (attempt={attempt}, "
                    f"model={self.model}): {type(e).__name__}: {e}",
                    exc_info=True,
                )
                return (
                    "**Notice:** An unexpected error occurred in the advisory service. "
                    "Please try again."
                )

        # Should never reach here, but satisfies type checker
        return "**Notice:** The advisory service is temporarily unavailable."


# Module-level singleton
llm_client = LLMClient()
