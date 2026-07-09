from functools import lru_cache
from typing import Literal

from pydantic import Field
from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    app_name: str = "GigaGuard"
    app_env: str = "local"
    app_log_level: str = "INFO"

    # "mock" lets the project run without external credentials.
    app_llm_provider: Literal["mock", "gigachat"] = "mock"
    app_embedding_provider: Literal["mock", "gigachat"] = "mock"
    app_search_backend: Literal["local", "opensearch", "elasticsearch"] = "local"

    database_url: str = "sqlite+aiosqlite:///./gigaguard.db"

    gigachat_credentials: str = ""
    gigachat_scope: str = "GIGACHAT_API_PERS"
    gigachat_verify_ssl_certs: bool = False
    gigachat_timeout_seconds: int = 60
    gigachat_embeddings_model: str = "Embeddings"

    opensearch_url: str = "http://localhost:9200"
    opensearch_index: str = "gigaguard_chunks"
    opensearch_username: str = ""
    opensearch_password: str = ""

    rag_top_k: int = Field(default=4, ge=1, le=10)
    rag_chunk_size: int = Field(default=900, ge=200, le=4000)
    rag_chunk_overlap: int = Field(default=150, ge=0, le=1000)
    rag_max_candidate_chunks: int = Field(default=300, ge=20, le=5000)

    celery_broker_url: str = "redis://redis:6379/0"
    celery_result_backend: str = "redis://redis:6379/1"

    model_config = SettingsConfigDict(
        env_file=".env",
        env_file_encoding="utf-8",
        extra="ignore",
    )


@lru_cache
def get_settings() -> Settings:
    return Settings()


settings = get_settings()
