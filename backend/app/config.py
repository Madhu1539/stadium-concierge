"""
Application configuration — reads from environment variables / .env file.
"""

from pydantic import field_validator
from pydantic_settings import BaseSettings


class Settings(BaseSettings):
    # ── Database ──
    database_url: str = "postgresql+asyncpg://stadium:stadium@localhost:5432/stadium_db"

    @field_validator("database_url", mode="before")
    @classmethod
    def assemble_db_url(cls, v: str) -> str:
        if isinstance(v, str):
            if v.startswith("postgresql://"):
                return v.replace("postgresql://", "postgresql+asyncpg://", 1)
            elif v.startswith("postgres://"):
                return v.replace("postgres://", "postgresql+asyncpg://", 1)
        return v

    # ── Google Gemini ──
    gemini_api_key: str = ""

    # ── Embedding model: "gemini" or "local" ──
    embedding_model: str = "gemini"

    # ── Application ──
    log_level: str = "INFO"
    cors_origins: str = "http://localhost:5173,http://localhost:3000"

    # ── Crowd simulation ──
    simulation_speed: float = 1.0

    # ── Retrieval ──
    retrieval_top_k: int = 5
    retrieval_min_score: float = 0.5

    # ── LLM ──
    llm_model: str = "gemini-3.5-flash"
    llm_max_tokens: int = 1536

    @property
    def cors_origin_list(self) -> list[str]:
        return [o.strip() for o in self.cors_origins.split(",") if o.strip()]

    model_config = {"env_file": (".env", "../.env"), "env_file_encoding": "utf-8", "extra": "ignore"}


settings = Settings()
