from __future__ import annotations

from app.core.config import settings


class OpenSearchChunkIndex:
    """Optional Phase 2 index adapter for OpenSearch/Elasticsearch.

    The local development path uses SQLite/PostgreSQL + local hybrid scoring so the
    project works out of the box. This adapter is intentionally isolated: enable it
    when OpenSearch/Elasticsearch is available and wire it into ingestion/retrieval.
    """

    def __init__(self) -> None:
        self.index_name = settings.opensearch_index

    def _client(self):
        if settings.app_search_backend == "elasticsearch":
            try:
                from elasticsearch import Elasticsearch
            except ImportError as exc:  # pragma: no cover
                raise RuntimeError("Install elasticsearch to use APP_SEARCH_BACKEND=elasticsearch") from exc
            return Elasticsearch(settings.opensearch_url)

        try:
            from opensearchpy import OpenSearch
        except ImportError as exc:  # pragma: no cover
            raise RuntimeError("Install opensearch-py to use APP_SEARCH_BACKEND=opensearch") from exc

        auth = None
        if settings.opensearch_username and settings.opensearch_password:
            auth = (settings.opensearch_username, settings.opensearch_password)
        return OpenSearch(settings.opensearch_url, http_auth=auth)

    def build_mapping(self, embedding_dimensions: int) -> dict:
        return {
            "settings": {"index": {"knn": True}},
            "mappings": {
                "properties": {
                    "chunk_id": {"type": "keyword"},
                    "document_id": {"type": "keyword"},
                    "document_title": {"type": "text", "fields": {"keyword": {"type": "keyword"}}},
                    "chunk_index": {"type": "integer"},
                    "text": {"type": "text"},
                    "embedding": {"type": "knn_vector", "dimension": embedding_dimensions},
                    "source": {"type": "keyword"},
                }
            },
        }

    def ensure_index(self, embedding_dimensions: int) -> None:
        client = self._client()
        if client.indices.exists(index=self.index_name):
            return
        client.indices.create(index=self.index_name, body=self.build_mapping(embedding_dimensions))

    def index_chunk(self, *, chunk_id: str, document_id: str, document_title: str, chunk_index: int, text: str, embedding: list[float], source: str | None) -> None:
        self.ensure_index(len(embedding))
        client = self._client()
        client.index(
            index=self.index_name,
            id=chunk_id,
            body={
                "chunk_id": chunk_id,
                "document_id": document_id,
                "document_title": document_title,
                "chunk_index": chunk_index,
                "text": text,
                "embedding": embedding,
                "source": source or "unknown",
            },
        )
