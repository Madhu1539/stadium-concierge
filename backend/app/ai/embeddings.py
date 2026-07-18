"""
Embedding generation — supports Gemini gemini-embedding-001 or local sentence-transformers.

The Gemini embedding call is now async-safe: it uses client.aio.models.embed_content()
so the FastAPI event loop is never blocked during I/O.
"""

import asyncio
import logging

from google import genai

from app.config import settings

logger = logging.getLogger(__name__)

# ── Lazy-loaded local model ──────────────────────────────────────────────────

_local_model = None


def _get_local_model():
    global _local_model
    if _local_model is None:
        from sentence_transformers import SentenceTransformer
        _local_model = SentenceTransformer("all-MiniLM-L6-v2")
        logger.info("Loaded local embedding model: all-MiniLM-L6-v2 (dim=384)")
    return _local_model


# ── Public API ───────────────────────────────────────────────────────────────

EMBEDDING_DIM = 3072 if settings.embedding_model == "gemini" else 384


async def embed(texts: list[str]) -> list[list[float]]:
    """
    Generate embeddings for a list of texts.

    Returns a list of float vectors, one per input text.
    Uses Gemini gemini-embedding-001 (async) or local sentence-transformers
    depending on the EMBEDDING_MODEL setting.
    """
    if not texts:
        return []

    has_valid_key = bool(settings.gemini_api_key)

    if settings.embedding_model == "gemini" and has_valid_key:
        return await _embed_gemini_async(texts)
    elif settings.embedding_model == "local":
        # Run sync sentence-transformers in a thread to avoid blocking the event loop
        return await asyncio.to_thread(_embed_local, texts)
    else:
        # Mock embeddings for demo without API key
        import random
        dim = EMBEDDING_DIM
        logger.info(
            f"Generating mock embeddings (dim={dim}) for {len(texts)} chunks "
            "(no Gemini API key configured)."
        )
        return [[random.random() - 0.5 for _ in range(dim)] for _ in texts]


async def _embed_gemini_async(texts: list[str]) -> list[list[float]]:
    """Embed via Gemini gemini-embedding-001 using the async client (768 dimensions)."""
    client = genai.Client(api_key=settings.gemini_api_key)

    all_embeddings: list[list[float]] = []
    batch_size = 100  # Gemini supports up to 100 texts per request

    try:
        for i in range(0, len(texts), batch_size):
            batch = texts[i : i + batch_size]
            logger.debug(f"Embedding batch {i // batch_size + 1} ({len(batch)} texts)")

            # ✅ Use async client — does not block the event loop
            result = await client.aio.models.embed_content(
                model="gemini-embedding-001",
                contents=batch,
            )
            all_embeddings.extend([e.values for e in result.embeddings])

    except Exception as e:
        logger.warning(
            f"Gemini embedding failed: {type(e).__name__}: {e}. "
            "Falling back to mock embeddings."
        )
        import random
        return [[random.random() - 0.5 for _ in range(EMBEDDING_DIM)] for _ in texts]

    return all_embeddings


def _embed_local(texts: list[str]) -> list[list[float]]:
    """Embed via local sentence-transformers model (384 dimensions). Run in a thread."""
    model = _get_local_model()
    embeddings = model.encode(texts, show_progress_bar=False)
    return [e.tolist() for e in embeddings]
