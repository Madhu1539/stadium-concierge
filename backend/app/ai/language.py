"""
Language detection and multilingual prompt instruction builder.
"""

import logging

from langdetect import detect, LangDetectException

logger = logging.getLogger(__name__)

# Supported languages: ISO 639-1 code → display name
SUPPORTED_LANGUAGES: dict[str, str] = {
    "en": "English",
    "es": "Spanish",
    "fr": "French",
    "ar": "Arabic",
    "pt": "Portuguese",
    "de": "German",
    "ja": "Japanese",
    "ko": "Korean",
    "zh-cn": "Chinese (Simplified)",
    "zh-tw": "Chinese (Traditional)",
    "hi": "Hindi",
    "it": "Italian",
    "nl": "Dutch",
    "ru": "Russian",
    "tr": "Turkish",
}


def detect_language(text: str) -> str:
    """
    Detect the language of a text string.

    Returns an ISO 639-1 language code (e.g., 'en', 'es', 'fr').
    Falls back to 'en' if detection fails or the language is unsupported.
    """
    if not text or len(text.strip()) < 3:
        return "en"

    try:
        detected = detect(text)
        # langdetect returns 'zh-cn', 'zh-tw' for Chinese variants
        if detected in SUPPORTED_LANGUAGES or detected.split("-")[0] in [
            k.split("-")[0] for k in SUPPORTED_LANGUAGES
        ]:
            logger.debug(f"Detected language: {detected} for text: '{text[:40]}...'")
            return detected
        else:
            logger.debug(f"Unsupported language detected: {detected}, falling back to 'en'")
            return "en"
    except LangDetectException:
        logger.warning(f"Language detection failed for: '{text[:40]}...', defaulting to 'en'")
        return "en"


def get_language_name(code: str) -> str:
    """Get the human-readable name for a language code."""
    return SUPPORTED_LANGUAGES.get(code, SUPPORTED_LANGUAGES.get(code.split("-")[0], "English"))


def build_language_instruction(language_code: str) -> str:
    """
    Build the prompt instruction that tells Gemini which language to respond in.

    If the language is English, returns an empty string (no special instruction needed).
    """
    if language_code == "en":
        return ""

    lang_name = get_language_name(language_code)
    return (
        f"IMPORTANT: The user is communicating in {lang_name}. "
        f"You MUST respond entirely in {lang_name}. "
        f"Translate any quoted information from the context into {lang_name}."
    )


async def translate_to_english(text: str, source_lang: str) -> str:
    """
    Translate a non-English query to English for better RAG retrieval.

    Uses Gemini for translation. Falls back to the original text on failure.
    The English translation is used ONLY for embedding/retrieval — the
    LLM still generates the response in the user's detected language.
    """
    if source_lang == "en":
        return text

    try:
        from google.genai import types
        from app.config import settings
        from app.ai.llm_client import llm_client

        if not settings.gemini_api_key:
            logger.debug("No Gemini API key — skipping query translation")
            return text

        lang_name = get_language_name(source_lang)

        response = await llm_client.client.aio.models.generate_content(
            model=settings.llm_model,
            contents=f"Translate the following {lang_name} text to English. Return ONLY the translation, nothing else:\n\n{text}",
            config=types.GenerateContentConfig(
                max_output_tokens=256,
                temperature=0.1,
            ),
        )
        translated = (response.text or "").strip()
        if translated:
            logger.info(f"Query translated: '{text[:40]}...' → '{translated[:40]}...'")
            return translated
        return text

    except Exception as e:
        logger.warning(f"Query translation failed: {type(e).__name__}: {e}. Using original text.")
        return text
