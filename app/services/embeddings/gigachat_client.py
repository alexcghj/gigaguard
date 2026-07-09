from __future__ import annotations

import asyncio

from app.core.config import settings
from app.services.embeddings.base import EmbeddingClient


class GigaChatEmbeddingClient(EmbeddingClient):
    """GigaChat embeddings adapter.

    The official SDK exposes embeddings via client.embeddings(..., model="Embeddings").
    We run the synchronous SDK method in a worker thread so ingestion does not block
    the FastAPI event loop.
    """

    async def embed_texts(self, texts: list[str]) -> list[list[float]]:
        if not settings.gigachat_credentials:
            raise RuntimeError("GIGACHAT_CREDENTIALS is empty. Put your authorization key into .env")

        return await asyncio.to_thread(self._embed_sync, texts)

    def _embed_sync(self, texts: list[str]) -> list[list[float]]:
        try:
            from gigachat import GigaChat
        except ImportError as exc:  # pragma: no cover
            raise RuntimeError("Package 'gigachat' is not installed. Run: pip install -r requirements.txt") from exc

        with GigaChat(
            credentials=settings.gigachat_credentials,
            scope=settings.gigachat_scope,
            verify_ssl_certs=settings.gigachat_verify_ssl_certs,
            timeout=float(settings.gigachat_timeout_seconds),
            max_retries=2,
        ) as client:
            result = client.embeddings(texts, model=settings.gigachat_embeddings_model)

        return [list(item.embedding) for item in result.data]
