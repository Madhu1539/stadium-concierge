"""
Chat API router — concierge conversation endpoints.
"""

import asyncio
import json
import logging

from fastapi import APIRouter, Depends, HTTPException, Request
from sqlalchemy.ext.asyncio import AsyncSession
from sse_starlette.sse import EventSourceResponse

from app.db.session import get_db
from app.schemas.chat import ChatHistoryResponse, ChatRequest, ChatResponse, MessageOut
from app.services.concierge import concierge_service
from app.db.models import ChatSession, Message

from sqlalchemy import select
import uuid

from app.ai.rate_limiter import check_chat_rate_limit

logger = logging.getLogger(__name__)
router = APIRouter(prefix="/api/chat", tags=["chat"])


@router.post("", response_model=ChatResponse, dependencies=[Depends(check_chat_rate_limit)])
async def chat(req: ChatRequest, db: AsyncSession = Depends(get_db)):
    """Non-streaming concierge chat — returns the full response."""
    return await concierge_service.reply(req, db)


@router.post("/stream", dependencies=[Depends(check_chat_rate_limit)])
async def chat_stream(request: Request, req: ChatRequest, db: AsyncSession = Depends(get_db)):
    """
    Streaming concierge chat via Server-Sent Events.

    Each event is a JSON object: {"token": "...", "done": false}
    The final event includes sources and session metadata.
    """

    async def event_generator():
        try:
            async for chunk in concierge_service.stream_reply(req, db):
                if await request.is_disconnected():
                    logger.info("Client disconnected during stream")
                    break
                yield {"data": json.dumps(chunk)}
        except asyncio.CancelledError:
            logger.info("SSE stream cancelled — client disconnected")
        except Exception as e:
            logger.error(f"SSE stream error: {e}")
            yield {"data": json.dumps({"error": str(e), "done": True})}

    return EventSourceResponse(event_generator())


@router.get("/history/{session_id}", response_model=ChatHistoryResponse)
async def get_history(session_id: str, db: AsyncSession = Depends(get_db)):
    """Retrieve conversation history for a given session."""
    try:
        session_uuid = uuid.UUID(session_id)
    except (ValueError, AttributeError):
        raise HTTPException(status_code=400, detail=f"Invalid session_id format: '{session_id}'")

    # Load session
    result = await db.execute(
        select(ChatSession).where(ChatSession.id == session_uuid)
    )
    session = result.scalar_one_or_none()
    if not session:
        return ChatHistoryResponse(session_id=session_id, language="en", messages=[])

    # Load messages
    msg_result = await db.execute(
        select(Message)
        .where(Message.session_id == session_uuid)
        .order_by(Message.id.asc())
    )
    messages = msg_result.scalars().all()

    return ChatHistoryResponse(
        session_id=session_id,
        language=session.language,
        messages=[
            MessageOut(
                role=m.role.value,
                content=m.content,
                sources=m.sources_json or [],
                created_at=m.created_at,
            )
            for m in messages
        ],
    )
