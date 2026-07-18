"""
Concierge service — orchestrates RAG retrieval → LLM generation → multilingual response.
"""

import json
import logging
import uuid
from collections.abc import AsyncIterator
from pathlib import Path

from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.ai.language import build_language_instruction, detect_language, translate_to_english
from app.ai.llm_client import llm_client
from app.ai.retriever import Retriever
from app.db.models import ChatSession, Message, MessageRole
from app.schemas.chat import ChatRequest, ChatResponse, SourceRef

logger = logging.getLogger(__name__)

# Load prompt template once
_PROMPT_TEMPLATE = (
    Path(__file__).parent.parent / "ai" / "prompts" / "concierge_system.txt"
).read_text(encoding="utf-8")

VENUE_NAME = "MetLife Stadium"
MAX_HISTORY_MESSAGES = 10


class ConciergeService:
    """Handles end-to-end concierge chat flow."""

    async def get_or_create_session(
        self, db: AsyncSession, session_id: str | None, language: str
    ) -> ChatSession:
        """Load an existing session or create a new one."""
        if session_id:
            try:
                parsed_uuid = uuid.UUID(session_id)
            except (ValueError, AttributeError):
                logger.warning(f"Invalid session_id format: '{session_id}', creating new session")
                parsed_uuid = None

            if parsed_uuid:
                result = await db.execute(
                    select(ChatSession).where(ChatSession.id == parsed_uuid)
                )
                session = result.scalar_one_or_none()
                if session:
                    return session

        # Create new session
        session = ChatSession(language=language)
        db.add(session)
        await db.flush()
        return session

    async def _load_history(
        self, db: AsyncSession, session_id: uuid.UUID
    ) -> list[dict]:
        """Load recent conversation history for context continuity."""
        result = await db.execute(
            select(Message)
            .where(Message.session_id == session_id)
            .order_by(Message.id.desc())
            .limit(MAX_HISTORY_MESSAGES)
        )
        messages = list(reversed(result.scalars().all()))
        return [{"role": m.role.value, "content": m.content} for m in messages]

    def _build_system_prompt(
        self, context: str, language_code: str
    ) -> str:
        """Assemble the full system prompt from template + context + language."""
        language_instruction = build_language_instruction(language_code)
        return _PROMPT_TEMPLATE.format(
            venue_name=VENUE_NAME,
            language_instruction=language_instruction,
            retrieved_context=context,
        )

    async def reply(
        self, req: ChatRequest, db: AsyncSession
    ) -> ChatResponse:
        """Non-streaming chat: returns the full response at once."""
        # 1. Detect language
        language = req.language if req.language != "auto" else detect_language(req.message)

        # 2. Get or create session
        session = await self.get_or_create_session(db, req.session_id, language)

        # 3. Translate query to English for better RAG retrieval (if non-English)
        retrieval_query = await translate_to_english(req.message, language)

        # 4. Retrieve relevant context
        retriever = Retriever(db)
        chunks = await retriever.search(retrieval_query)
        context = Retriever.format_context(chunks)

        # 5. Persist user message BEFORE calling the LLM
        #    so it gets an earlier created_at than the assistant message.
        user_msg = Message(
            session_id=session.id, role=MessageRole.USER, content=req.message
        )
        db.add(user_msg)
        await db.flush()

        # 6. Build prompt and message history
        system_prompt = self._build_system_prompt(context, language)
        history = await self._load_history(db, session.id)

        # 7. Generate response
        full_reply = await llm_client.generate(system_prompt, history)

        # 8. Persist assistant message AFTER the LLM response
        sources = [
            SourceRef(
                file=c.source_file, title=c.title, excerpt=c.text[:150], score=c.score
            )
            for c in chunks
        ]
        assistant_msg = Message(
            session_id=session.id,
            role=MessageRole.ASSISTANT,
            content=full_reply,
            sources_json=[s.model_dump() for s in sources],
        )
        db.add(assistant_msg)
        await db.flush()

        return ChatResponse(
            session_id=str(session.id),
            reply=full_reply,
            sources=sources,
            detected_language=language,
        )

    async def stream_reply(
        self, req: ChatRequest, db: AsyncSession
    ) -> AsyncIterator[dict]:
        """
        Streaming chat: yields SSE-compatible dicts with token chunks.

        Final event includes sources and session metadata.
        """
        # 1. Detect language
        language = req.language if req.language != "auto" else detect_language(req.message)

        # 2. Get or create session
        session = await self.get_or_create_session(db, req.session_id, language)

        # 3. Translate query to English for better RAG retrieval (if non-English)
        retrieval_query = await translate_to_english(req.message, language)

        # 4. Retrieve context
        retriever = Retriever(db)
        chunks = await retriever.search(retrieval_query)
        context = Retriever.format_context(chunks)

        # 5. Persist user message BEFORE calling the LLM
        #    so it gets an earlier created_at / id than the assistant message.
        user_msg = Message(
            session_id=session.id, role=MessageRole.USER, content=req.message
        )
        db.add(user_msg)
        await db.flush()

        # 6. Build prompt — history now includes the just-persisted user message
        system_prompt = self._build_system_prompt(context, language)
        history = await self._load_history(db, session.id)

        # 7. Stream response
        full_reply_parts: list[str] = []
        async for token in llm_client.generate_stream(system_prompt, history):
            full_reply_parts.append(token)
            yield {"token": token, "done": False}

        full_reply = "".join(full_reply_parts)

        # 8. Persist assistant message AFTER the stream completes
        sources = [
            SourceRef(
                file=c.source_file, title=c.title, excerpt=c.text[:150], score=c.score
            )
            for c in chunks
        ]
        assistant_msg = Message(
            session_id=session.id,
            role=MessageRole.ASSISTANT,
            content=full_reply,
            sources_json=[s.model_dump() for s in sources],
        )
        db.add(assistant_msg)
        await db.flush()

        # 9. Final event with metadata
        yield {
            "token": "",
            "done": True,
            "sources": [s.model_dump() for s in sources],
            "session_id": str(session.id),
            "detected_language": language,
        }


# Module-level singleton
concierge_service = ConciergeService()
