"""
SQLAlchemy ORM models for the AI Stadium Concierge.
"""

import enum
import uuid
from datetime import datetime

from pgvector.sqlalchemy import Vector
from sqlalchemy import (
    Column,
    DateTime,
    Enum,
    Float,
    ForeignKey,
    Index,
    Integer,
    String,
    Text,
    Boolean,
    func,
)
from sqlalchemy.dialects.postgresql import JSON, UUID
from sqlalchemy.orm import DeclarativeBase, Mapped, mapped_column, relationship


# ── Base ──────────────────────────────────────────────────────────────────────


class Base(DeclarativeBase):
    pass


# ── Enums ─────────────────────────────────────────────────────────────────────


class ZoneType(str, enum.Enum):
    GATE = "gate"
    SECTION = "section"
    CONCOURSE = "concourse"
    PARKING_LOT = "parking_lot"
    RESTROOM = "restroom"
    CONCESSION = "concession"


class ReadingSource(str, enum.Enum):
    SENSOR = "sensor"
    SIMULATED = "simulated"


class Severity(str, enum.Enum):
    GREEN = "green"
    YELLOW = "yellow"
    RED = "red"


class MessageRole(str, enum.Enum):
    USER = "user"
    ASSISTANT = "assistant"


# ── Venue & Zones ─────────────────────────────────────────────────────────────


class Venue(Base):
    __tablename__ = "venues"

    id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True), primary_key=True, default=uuid.uuid4
    )
    name: Mapped[str] = mapped_column(String(255), nullable=False)
    city: Mapped[str] = mapped_column(String(255), nullable=False)
    capacity: Mapped[int] = mapped_column(Integer, nullable=False)
    metadata_json: Mapped[dict | None] = mapped_column(JSON, nullable=True)
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), server_default=func.now()
    )

    zones: Mapped[list["Zone"]] = relationship(back_populates="venue", cascade="all, delete-orphan")


class Zone(Base):
    __tablename__ = "zones"

    id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True), primary_key=True, default=uuid.uuid4
    )
    venue_id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True), ForeignKey("venues.id", ondelete="CASCADE"), nullable=False
    )
    name: Mapped[str] = mapped_column(String(255), nullable=False)
    zone_type: Mapped[ZoneType] = mapped_column(Enum(ZoneType), nullable=False, index=True)
    capacity: Mapped[int] = mapped_column(Integer, nullable=False, default=1000)
    geo_json: Mapped[dict | None] = mapped_column(JSON, nullable=True)

    venue: Mapped["Venue"] = relationship(back_populates="zones")
    readings: Mapped[list["CrowdReading"]] = relationship(back_populates="zone")
    alerts: Mapped[list["Alert"]] = relationship(back_populates="zone")


# ── RAG Documents ─────────────────────────────────────────────────────────────

from app.config import settings
import json

is_sqlite = settings.database_url.startswith("sqlite")

if is_sqlite:
    from sqlalchemy import Text as SqliteText
    from sqlalchemy.types import TypeDecorator
    
    class SQLiteVector(TypeDecorator):
        impl = SqliteText
        cache_ok = True
        
        def process_bind_param(self, value, dialect):
            if value is not None:
                return json.dumps(value)
            return None
            
        def process_result_value(self, value, dialect):
            if value is not None:
                return json.loads(value)
            return None
            
    VectorColumnType = SQLiteVector()
    DocumentTableArgs = (
        Index("uq_document_source_chunk", "source_file", "chunk_index", unique=True),
    )
else:
    from pgvector.sqlalchemy import Vector
    # Dimension must match the embedding model output:
    # gemini-embedding-001 = 3072, sentence-transformers/all-MiniLM-L6-v2 = 384
    dim = 3072 if settings.embedding_model == "gemini" else 384
    VectorColumnType = Vector(dim)
    DocumentTableArgs = (
        Index(
            "ix_document_embedding_hnsw",
            "embedding",
            postgresql_using="hnsw",
            postgresql_ops={"embedding": "vector_cosine_ops"},
        ),
        Index("uq_document_source_chunk", "source_file", "chunk_index", unique=True),
    )


class Document(Base):
    __tablename__ = "documents"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    title: Mapped[str] = mapped_column(String(255), nullable=False)
    source_file: Mapped[str] = mapped_column(String(255), nullable=False)
    chunk_index: Mapped[int] = mapped_column(Integer, nullable=False, default=0)
    chunk_text: Mapped[str] = mapped_column(Text, nullable=False)
    embedding = mapped_column(VectorColumnType, nullable=True)
    metadata_json: Mapped[dict | None] = mapped_column(JSON, nullable=True)
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), server_default=func.now()
    )

    __table_args__ = DocumentTableArgs



# ── Crowd Density ─────────────────────────────────────────────────────────────


class CrowdReading(Base):
    __tablename__ = "crowd_readings"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    zone_id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True), ForeignKey("zones.id", ondelete="CASCADE"), nullable=False
    )
    timestamp: Mapped[datetime] = mapped_column(DateTime(timezone=True), nullable=False)
    density: Mapped[float] = mapped_column(Float, nullable=False)  # 0.0 – 1.0
    headcount: Mapped[int] = mapped_column(Integer, nullable=False, default=0)
    source: Mapped[ReadingSource] = mapped_column(
        Enum(ReadingSource), nullable=False, default=ReadingSource.SIMULATED
    )

    zone: Mapped["Zone"] = relationship(back_populates="readings")

    __table_args__ = (
        Index("ix_crowd_zone_ts", "zone_id", "timestamp"),
    )


# ── Alerts / Advisories ──────────────────────────────────────────────────────


class Alert(Base):
    __tablename__ = "alerts"

    id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True), primary_key=True, default=uuid.uuid4
    )
    zone_id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True), ForeignKey("zones.id", ondelete="CASCADE"), nullable=False
    )
    severity: Mapped[Severity] = mapped_column(Enum(Severity), nullable=False)
    headline: Mapped[str] = mapped_column(String(500), nullable=False)
    body_text: Mapped[str] = mapped_column(Text, nullable=False, default="")
    staff_briefing: Mapped[str] = mapped_column(Text, nullable=False, default="")
    is_active: Mapped[bool] = mapped_column(Boolean, default=True)
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), server_default=func.now()
    )
    expires_at: Mapped[datetime | None] = mapped_column(
        DateTime(timezone=True), nullable=True
    )

    zone: Mapped["Zone"] = relationship(back_populates="alerts")


# ── Chat ──────────────────────────────────────────────────────────────────────


class ChatSession(Base):
    __tablename__ = "chat_sessions"

    id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True), primary_key=True, default=uuid.uuid4
    )
    language: Mapped[str] = mapped_column(String(10), nullable=False, default="auto")
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), server_default=func.now()
    )

    messages: Mapped[list["Message"]] = relationship(
        back_populates="session", cascade="all, delete-orphan", order_by="Message.created_at"
    )


class Message(Base):
    __tablename__ = "messages"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    session_id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True), ForeignKey("chat_sessions.id", ondelete="CASCADE"), nullable=False
    )
    role: Mapped[MessageRole] = mapped_column(Enum(MessageRole), nullable=False)
    content: Mapped[str] = mapped_column(Text, nullable=False)
    sources_json: Mapped[dict | None] = mapped_column(JSON, nullable=True)
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), server_default=func.now()
    )

    session: Mapped["ChatSession"] = relationship(back_populates="messages")
