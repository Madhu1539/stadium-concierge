"""
RAG retrieval — cosine similarity search against the pgvector document index.
"""

import logging
from dataclasses import dataclass

from sqlalchemy import select, text
from sqlalchemy.ext.asyncio import AsyncSession

from app.ai.embeddings import embed
from app.config import settings
from app.db.models import Document

logger = logging.getLogger(__name__)


@dataclass
class RetrievedChunk:
    """A single retrieved document chunk with its relevance score."""
    text: str
    source_file: str
    title: str
    score: float


def cosine_similarity(v1: list[float], v2: list[float]) -> float:
    """Calculate cosine similarity between two vectors."""
    import math
    if not v1 or not v2 or len(v1) != len(v2):
        return 0.0
    dot = sum(a * b for a, b in zip(v1, v2))
    norm_a = math.sqrt(sum(a * a for a in v1))
    norm_b = math.sqrt(sum(b * b for b in v2))
    if norm_a == 0 or norm_b == 0:
        return 0.0
    return dot / (norm_a * norm_b)


class Retriever:
    """Performs vector similarity search against the documents table."""

    def __init__(self, db: AsyncSession):
        self.db = db

    async def search(
        self,
        query: str,
        top_k: int | None = None,
        min_score: float | None = None,
    ) -> list[RetrievedChunk]:
        """
        Embed the query, then find the top-K most similar document chunks.
        Uses in-memory cosine similarity for SQLite, or pgvector HNSW index for Postgres.
        """
        top_k = top_k or settings.retrieval_top_k
        min_score = min_score or settings.retrieval_min_score

        # 1. Embed the query
        query_vectors = await embed([query])
        if not query_vectors:
            return []
        query_vec = query_vectors[0]

        is_sqlite = settings.database_url.startswith("sqlite")

        if is_sqlite:
            # 2a. SQLite in-memory cosine similarity search
            stmt = select(
                Document.chunk_text,
                Document.source_file,
                Document.title,
                Document.embedding,
            ).where(Document.embedding.is_not(None))

            result = await self.db.execute(stmt)
            rows = result.all()

            scored_rows = []
            for row in rows:
                if row.embedding:
                    score = cosine_similarity(query_vec, row.embedding)
                    scored_rows.append((row.chunk_text, row.source_file, row.title, score))

            scored_rows.sort(key=lambda x: x[3], reverse=True)
            rows_to_process = scored_rows[:top_k]

            chunks = []
            for text_val, source_file, title, score in rows_to_process:
                if score >= min_score:
                    chunks.append(
                        RetrievedChunk(
                            text=text_val,
                            source_file=source_file,
                            title=title,
                            score=round(score, 4),
                        )
                    )
        else:
            # 2b. Cosine similarity search via pgvector's <=> operator
            stmt = (
                select(
                    Document.chunk_text,
                    Document.source_file,
                    Document.title,
                    (1 - Document.embedding.cosine_distance(query_vec)).label("score"),
                )
                .where(Document.embedding.is_not(None))
                .order_by(Document.embedding.cosine_distance(query_vec))
                .limit(top_k)
            )

            result = await self.db.execute(stmt)
            rows = result.all()

            chunks = []
            for row in rows:
                score = float(row.score)
                if score >= min_score:
                    chunks.append(
                        RetrievedChunk(
                            text=row.chunk_text,
                            source_file=row.source_file,
                            title=row.title,
                            score=round(score, 4),
                        )
                    )

        logger.info(
            f"Retrieval: query='{query[:50]}...' → {len(chunks)} chunks above threshold"
        )
        return chunks


    @staticmethod
    def format_context(chunks: list[RetrievedChunk]) -> str:
        """Format retrieved chunks into a context string for the LLM prompt.
        
        Uses clean formatting without internal metadata (scores, filenames)
        to avoid wasting tokens and confusing the model.
        """
        if not chunks:
            return "No relevant information found in the knowledge base."

        parts = []
        for i, chunk in enumerate(chunks, 1):
            parts.append(
                f"[Source {i}: {chunk.title}]\n"
                f"{chunk.text}"
            )
        return "\n\n---\n\n".join(parts)
