"""
Pydantic request/response models for the Chat API.
"""

from datetime import datetime

from pydantic import BaseModel, Field


class SourceRef(BaseModel):
    """A reference to a knowledge base source used in the answer."""
    file: str
    title: str
    excerpt: str = ""
    score: float = 0.0


class ChatRequest(BaseModel):
    """Incoming chat message from the user."""
    session_id: str | None = Field(
        default=None,
        description="Existing session ID to continue a conversation. Auto-created if omitted.",
    )
    message: str = Field(
        ...,
        min_length=1,
        max_length=2000,
        description="The user's message text.",
    )
    language: str = Field(
        default="auto",
        description="Language preference: 'auto' for detection, or ISO 639-1 code.",
    )


class ChatResponse(BaseModel):
    """Full response returned by the non-streaming chat endpoint."""
    session_id: str
    reply: str
    sources: list[SourceRef] = []
    detected_language: str = "en"


class ChatStreamEvent(BaseModel):
    """A single SSE event during streaming."""
    token: str = ""
    done: bool = False
    sources: list[SourceRef] = []
    session_id: str = ""
    detected_language: str = ""


class MessageOut(BaseModel):
    """A single message in the conversation history."""
    role: str
    content: str
    sources: list[SourceRef] = []
    created_at: datetime


class ChatHistoryResponse(BaseModel):
    """Full conversation history for a session."""
    session_id: str
    language: str
    messages: list[MessageOut] = []
