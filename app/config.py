"""Application configuration via environment variables."""

from pydantic import Field
from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    """Application settings loaded from .env file."""

    model_config = SettingsConfigDict(
        env_file=".env",
        env_file_encoding="utf-8",
        extra="ignore",
    )

    # Database
    database_url: str = Field(
        default="postgresql+asyncpg://dev:dev@localhost:5432/thai_legal",
        description="PostgreSQL connection URL",
    )

    # LLM
    llm_base_url: str = Field(
        default="http://localhost:8000/v1",
        description="OpenAI-compatible LLM endpoint (vLLM)",
    )
    llm_model: str = Field(default="scb10x/typhoon2-qwen2.5-7b-instruct")
    llm_api_key: str = Field(default="local")

    # Embedding
    embedding_model: str = Field(default="intfloat/multilingual-e5-small")
    embedding_dim: int = Field(default=384, description="Embedding vector dimensions")
    embedding_device: str = Field(default="cpu")

    # Reranker
    reranker_model: str = Field(default="BAAI/bge-reranker-v2-m3")

    # Scraping
    scraper_user_agent: str = Field(
        default="ThaiLegalAI-Educational-Bot/1.0",
        description="User-Agent header for web scraping",
    )
    scraper_rate_limit_seconds: float = Field(default=2.0, ge=1.0)
    scraper_timeout_seconds: float = Field(default=30.0)

    # App
    log_level: str = Field(default="INFO")
    env: str = Field(default="development")


settings = Settings()
