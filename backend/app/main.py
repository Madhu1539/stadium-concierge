"""
FastAPI application factory — main entry point.
"""

import logging
from contextlib import asynccontextmanager

from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware

from app.api import chat, crowd, health
from app.config import settings
from app.db.models import Base
from app.db.session import engine

logging.basicConfig(
    level=getattr(logging, settings.log_level),
    format="%(asctime)s %(levelname)-8s [%(name)s] %(message)s",
)
logger = logging.getLogger(__name__)


@asynccontextmanager
async def lifespan(app: FastAPI):
    """Startup: create tables if needed. Shutdown: dispose engine."""
    logger.info("🏟️  AI Stadium Concierge starting up...")
    
    from app.db.session import engine, switch_to_sqlite
    
    try:
        async with engine.begin() as conn:
            if engine.dialect.name == "postgresql":
                from sqlalchemy import text
                await conn.execute(text("CREATE EXTENSION IF NOT EXISTS vector;"))
                await conn.execute(text('CREATE EXTENSION IF NOT EXISTS "uuid-ossp";'))
            await conn.run_sync(Base.metadata.create_all)
    except Exception as e:
        logger.error(f"❌ Database initialization failed: {e}")
        await switch_to_sqlite()
        
        # Try creating tables on the fallback SQLite engine
        from app.db.session import engine as fallback_engine
        async with fallback_engine.begin() as conn:
            await conn.run_sync(Base.metadata.create_all)
            
    logger.info("✅ Database tables ready")
    yield
    
    from app.db.session import engine as current_engine
    await current_engine.dispose()
    logger.info("👋 Shutting down")



app = FastAPI(
    title="AI Stadium Concierge",
    description="GenAI-powered assistant for Smart Stadiums — FIFA World Cup 2026",
    version="0.1.0",
    lifespan=lifespan,
)

# ── CORS ──────────────────────────────────────────────────────────────────────

app.add_middleware(
    CORSMiddleware,
    allow_origins=settings.cors_origin_list,
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# ── Routers ───────────────────────────────────────────────────────────────────

app.include_router(health.router)
app.include_router(chat.router)
app.include_router(crowd.router)


@app.get("/")
async def root():
    return {
        "service": "AI Stadium Concierge",
        "docs": "/docs",
        "health": "/api/health",
    }
