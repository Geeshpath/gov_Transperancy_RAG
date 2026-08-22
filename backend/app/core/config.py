"""
Centralized application configuration.

All environment-driven configuration lives here. Nothing else in the
codebase should call os.environ directly -- import `settings` instead.
This is also where we choose *which* provider implementation backs each
of the pluggable interfaces (embedding / reranker / LLM), so swapping
providers is a one-line config change, not a code change.
"""
from functools import lru_cache
from typing import Literal

from pydantic import Field
from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    model_config = SettingsConfigDict(env_file=".env", env_file_encoding="utf-8", extra="ignore")

    # --- App ---
    app_name: str = "Gov-Transparency-RAG"
    environment: Literal["development", "staging", "production", "test"] = "development"
    api_v1_prefix: str = "/api/v1"
    debug: bool = False

    # --- Security ---
    secret_key: str = Field(default="CHANGE_ME_IN_PRODUCTION")
    access_token_expire_minutes: int = 60 * 12
    algorithm: str = "HS256"
    cors_origins: list[str] = ["http://localhost:5173", "http://localhost:3000"]

    # --- Database ---
    database_url: str = Field(
        default="postgresql+asyncpg://postgres:postgres@localhost:5432/gov_transparency"
    )
    database_url_sync: str = Field(
        default="postgresql+psycopg2://postgres:postgres@localhost:5432/gov_transparency"
    )

    # --- Redis ---
    redis_url: str = Field(default="redis://localhost:6379/0")
    cache_ttl_seconds: int = 60 * 30  # 30 min default cache for query results
    rate_limit_per_minute: int = 30

    # --- Celery ---
    celery_broker_url: str = Field(default="redis://localhost:6379/1")
    celery_result_backend: str = Field(default="redis://localhost:6379/2")

    # --- Vector store (Pinecone) ---
    pinecone_api_key: str = Field(default="")
    pinecone_environment: str = Field(default="us-east-1")
    pinecone_index_name: str = Field(default="gov-transparency-docs")
    pinecone_namespace: str = Field(default="federal-court-records")
    vector_dimension: int = 768  # gemini-embedding-001 default output dim (configurable)

    # --- Provider selection (swap without touching code) ---
    embedding_provider: Literal["gemini", "openai", "local"] = "gemini"
    reranker_provider: Literal["cohere", "none"] = "cohere"
    llm_provider: Literal["gemini", "openai", "anthropic"] = "gemini"

    # --- Provider credentials ---
    gemini_api_key: str = Field(default="")
    openai_api_key: str = Field(default="")
    anthropic_api_key: str = Field(default="")
    cohere_api_key: str = Field(default="")

    # --- Model names (per provider, overridable) ---
    gemini_embedding_model: str = "models/text-embedding-004"
    gemini_llm_model: str = "gemini-1.5-pro"
    cohere_rerank_model: str = "rerank-english-v3.0"

    # --- Chunking ---
    chunk_target_tokens: int = 450
    chunk_overlap_tokens: int = 80

    # --- Retrieval ---
    retrieval_top_k_vector: int = 25
    retrieval_top_k_bm25: int = 25
    retrieval_top_k_final: int = 8
    hybrid_alpha: float = 0.5  # weight between vector (1.0) and keyword (0.0) scores

    # --- Ingestion sources ---
    courtlistener_api_base: str = "https://www.courtlistener.com/api/rest/v4"
    courtlistener_api_token: str = Field(default="")
    ingestion_download_dir: str = "/data/raw_documents"


@lru_cache
def get_settings() -> Settings:
    return Settings()


settings = get_settings()
