from functools import lru_cache

from app.core.config import settings
from app.services.embeddings.base import EmbeddingClient
from app.services.embeddings.gigachat_client import GigaChatEmbeddingClient
from app.services.embeddings.mock_client import MockEmbeddingClient


@lru_cache
def get_embedding_client() -> EmbeddingClient:
    if settings.app_embedding_provider == "gigachat":
        return GigaChatEmbeddingClient()
    return MockEmbeddingClient()
