"""
Knowledge base ingestion — chunks Markdown documents, generates embeddings,
and upserts them into the documents table.

Usage: python -m scripts.ingest_knowledge
"""

import asyncio
import logging
import re
from pathlib import Path

from sqlalchemy import select
from sqlalchemy.ext.asyncio import create_async_engine, async_sessionmaker

from app.ai.embeddings import embed
from app.config import settings
from app.db.models import Base, Document

logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)

KNOWLEDGE_DIR = Path(__file__).parent.parent / "data" / "knowledge_base"


def chunk_markdown(filepath: Path) -> list[dict]:
    """
    Split a Markdown file into chunks by ## headers.

    Returns list of dicts with 'title', 'source_file', 'chunk_index', 'chunk_text'.
    """
    text = filepath.read_text(encoding="utf-8")
    filename = filepath.name

    # Extract document title (first # header)
    doc_title_match = re.match(r"^#\s+(.+)", text, re.MULTILINE)
    doc_title = doc_title_match.group(1).strip() if doc_title_match else filename

    # Split by ## headers
    sections = re.split(r"\n(?=## )", text)
    chunks = []

    for idx, section in enumerate(sections):
        section = section.strip()
        if not section:
            continue

        # Extract section title
        section_title_match = re.match(r"^##\s+(.+)", section, re.MULTILINE)
        title = (
            f"{doc_title} > {section_title_match.group(1).strip()}"
            if section_title_match
            else doc_title
        )

        chunks.append({
            "title": title,
            "source_file": filename,
            "chunk_index": idx,
            "chunk_text": section,
        })

    return chunks


async def ingest():
    """Ingest all knowledge base Markdown files into the vector store."""
    if not KNOWLEDGE_DIR.exists():
        logger.error(f"Knowledge directory not found: {KNOWLEDGE_DIR}")
        return

    md_files = sorted(KNOWLEDGE_DIR.glob("*.md"))
    if not md_files:
        logger.error("No .md files found in knowledge base directory")
        return

    logger.info(f"Found {len(md_files)} knowledge base files")

    # Chunk all files
    all_chunks: list[dict] = []
    for filepath in md_files:
        chunks = chunk_markdown(filepath)
        all_chunks.extend(chunks)
        logger.info(f"  {filepath.name}: {len(chunks)} chunks")

    logger.info(f"Total chunks: {len(all_chunks)}")

    # Generate embeddings
    texts = [c["chunk_text"] for c in all_chunks]
    logger.info("Generating embeddings...")
    embeddings = await embed(texts)
    logger.info(f"Generated {len(embeddings)} embeddings (dim={len(embeddings[0]) if embeddings else '?'})")

    # Upsert into database
    from app.db.session import engine, async_session_factory, switch_to_sqlite

    try:
        async with engine.begin() as conn:
            await conn.run_sync(Base.metadata.create_all)
    except Exception as e:
        logger.error(f"❌ PostgreSQL connection failed: {e}. Falling back to SQLite.")
        await switch_to_sqlite()
        
        from app.db.session import engine as fallback_engine
        async with fallback_engine.begin() as conn:
            await conn.run_sync(Base.metadata.create_all)

    # Re-import active factories
    from app.db.session import engine as active_engine, async_session_factory as active_session_factory

    async with active_session_factory() as db:
        for chunk, embedding in zip(all_chunks, embeddings):
            # Check if this chunk already exists
            existing = await db.execute(
                select(Document).where(
                    Document.source_file == chunk["source_file"],
                    Document.chunk_index == chunk["chunk_index"],
                )
            )
            doc = existing.scalar_one_or_none()

            if doc:
                # Update existing
                doc.title = chunk["title"]
                doc.chunk_text = chunk["chunk_text"]
                doc.embedding = embedding
            else:
                # Insert new
                doc = Document(
                    title=chunk["title"],
                    source_file=chunk["source_file"],
                    chunk_index=chunk["chunk_index"],
                    chunk_text=chunk["chunk_text"],
                    embedding=embedding,
                )
                db.add(doc)

        await db.commit()
        logger.info(f"✅ Upserted {len(all_chunks)} document chunks into the vector store")

    await active_engine.dispose()



if __name__ == "__main__":
    asyncio.run(ingest())
