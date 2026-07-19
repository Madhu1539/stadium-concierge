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

@pytest.mark.asyncio
async def test_chat_concierge_stream_endpoint(client: AsyncClient):
    """Test that the SSE chat stream endpoint returns streaming tokens."""
    mock_tokens = ["Hello", " world", "!"]

    async def mock_stream_reply(*args, **kwargs):
        for token in mock_tokens:
            yield {"token": token, "done": False}
        yield {
            "token": "",
            "done": True,
            "sources": [],
            "session_id": str(uuid.uuid4()),
            "detected_language": "en"
        }

    with patch("app.services.concierge.concierge_service.stream_reply") as mock_stream:
        mock_stream.side_effect = mock_stream_reply

        payload = {
            "message": "Hello stream",
            "language": "en",
            "session_id": None
        }

        async with client.stream("POST", "/api/chat/stream", json=payload) as response:
            assert response.status_code == 200
            assert "text/event-stream" in response.headers["content-type"]
            
            body = ""
            async for line in response.aiter_lines():
                if line.startswith("data: "):
                    body += line[6:]
            
            assert "Hello" in body
            assert "world" in body
            assert '"done": true' in body

@pytest.mark.asyncio
async def test_chat_rate_limiting(client: AsyncClient):
    """Test that the rate limiter blocks requests after exceeding the limit."""
    from app.ai.rate_limiter import chat_rate_limiter
    
    # Temporarily set rate limiter capacity to 1 for easy testing
    original_rate = chat_rate_limiter.rate
    original_capacity = chat_rate_limiter.capacity
    chat_rate_limiter.rate = 1
    chat_rate_limiter.capacity = 1
    chat_rate_limiter.tokens.clear()
    
    try:
        payload = {
            "message": "Rate limit test",
            "language": "en",
            "session_id": None
        }
        
        with patch("app.services.concierge.llm_client.generate", new_callable=AsyncMock) as mock_llm_gen, \
             patch("app.ai.retriever.Retriever.search", new_callable=AsyncMock) as mock_retrieval, \
             patch("app.services.concierge.translate_to_english", new_callable=AsyncMock) as mock_translate:
            
            mock_llm_gen.return_value = "Response"
            mock_retrieval.return_value = []
            mock_translate.side_effect = lambda text, lang: text
            
            # First request should pass
            res1 = await client.post("/api/chat", json=payload)
            assert res1.status_code == 200
            
            # Second request should be rate limited (429)
            res2 = await client.post("/api/chat", json=payload)
            assert res2.status_code == 429
            assert "Too Many Requests" in res2.json()["detail"]
    finally:
        # Restore rate limiter settings
        chat_rate_limiter.rate = original_rate
        chat_rate_limiter.capacity = original_capacity
        chat_rate_limiter.tokens.clear()
