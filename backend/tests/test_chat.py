import pytest
import uuid
from unittest.mock import AsyncMock, patch
from httpx import AsyncClient
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession
from app.db.models import ChatSession, Message, MessageRole

@pytest.mark.asyncio
async def test_chat_concierge_creates_session_and_persists_messages(client: AsyncClient, db_session: AsyncSession):
    """Test that submitting a chat query creates a new session and persists both user/bot messages."""
    
    # Mock both the LLM generator and retriever
    mock_reply = "Welcome to MetLife Stadium! Halal concessions are located in Section 117 and 133."
    mock_chunks = [] # Empty chunks for mock RAG

    with patch("app.services.concierge.llm_client.generate", new_callable=AsyncMock) as mock_llm_gen, \
         patch("app.ai.retriever.Retriever.search", new_callable=AsyncMock) as mock_retrieval, \
         patch("app.services.concierge.translate_to_english", new_callable=AsyncMock) as mock_translate:
        
        mock_llm_gen.return_value = mock_reply
        mock_retrieval.return_value = mock_chunks
        mock_translate.side_effect = lambda text, lang: text # Identity translation

        payload = {
            "message": "Where can I find halal food?",
            "language": "en",
            "session_id": None
        }

        response = await client.post("/api/chat", json=payload)
        assert response.status_code == 200
        data = response.json()
        
        # Verify response structure
        assert data["reply"] == mock_reply
        assert "session_id" in data
        session_id = data["session_id"]

        # Verify session and messages are persisted in DB
        session_uuid = uuid.UUID(session_id)
        result = await db_session.execute(
            select(ChatSession).where(ChatSession.id == session_uuid)
        )
        session = result.scalar_one_or_none()
        assert session is not None
        assert session.language == "en"

        msg_result = await db_session.execute(
            select(Message).where(Message.session_id == session_uuid).order_by(Message.id)
        )
        messages = msg_result.scalars().all()
        assert len(messages) == 2
        assert messages[0].role == MessageRole.USER
        assert messages[0].content == "Where can I find halal food?"
        assert messages[1].role == MessageRole.ASSISTANT
        assert messages[1].content == mock_reply

@pytest.mark.asyncio
async def test_chat_concierge_retrieves_history(client: AsyncClient, db_session: AsyncSession):
    """Test retrieving chat history for an existing session."""
    session = ChatSession(id=uuid.uuid4(), language="en")
    db_session.add(session)
    await db_session.flush()

    msg1 = Message(session_id=session.id, role=MessageRole.USER, content="Hello")
    msg2 = Message(session_id=session.id, role=MessageRole.ASSISTANT, content="Hi there!")
    db_session.add_all([msg1, msg2])
    await db_session.commit()

    response = await client.get(f"/api/chat/history/{session.id}")
    assert response.status_code == 200
    data = response.json()
    assert data["session_id"] == str(session.id)
    assert len(data["messages"]) == 2
    assert data["messages"][0]["role"] == "user"
    assert data["messages"][0]["content"] == "Hello"
    assert data["messages"][1]["role"] == "assistant"
    assert data["messages"][1]["content"] == "Hi there!"
