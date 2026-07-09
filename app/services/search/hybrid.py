from __future__ import annotations

import json
import math
import re
from dataclasses import dataclass

from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.config import settings
from app.db.models import DocumentChunk
from app.schemas.chat import SourceChunk
from app.services.embeddings import get_embedding_client


@dataclass(frozen=True)
class HybridScore:
    chunk: DocumentChunk
    lexical_score: float
    vector_score: float
    score: float


class HybridRetriever:
    """Production-RAG retriever interface.

    Current implementation supports local hybrid retrieval with deterministic/mock
    embeddings or GigaChat embeddings saved in PostgreSQL/SQLite. The same public
    contract is ready for OpenSearch/Elasticsearch adapters.
    """

    def __init__(self, lexical_weight: float = 0.45, vector_weight: float = 0.55) -> None:
        self.lexical_weight = lexical_weight
        self.vector_weight = vector_weight

    async def retrieve(self, session: AsyncSession, query: str, top_k: int | None = None) -> list[SourceChunk]:
        top_k = top_k or settings.rag_top_k
        query_terms = self._tokenize(query)
        query_embedding = (await get_embedding_client().embed_texts([query]))[0]

        result = await session.execute(
            select(DocumentChunk)
            .order_by(DocumentChunk.created_at.desc())
            .limit(settings.rag_max_candidate_chunks)
        )
        chunks = list(result.scalars().all())

        scored: list[HybridScore] = []
        for chunk in chunks:
            lexical_score = self._lexical_score(query_terms, chunk.text)
            vector_score = self._vector_score(query_embedding, chunk.embedding_json)
            final_score = (self.lexical_weight * lexical_score) + (self.vector_weight * vector_score)
            if final_score > 0:
                scored.append(
                    HybridScore(
                        chunk=chunk,
                        lexical_score=lexical_score,
                        vector_score=vector_score,
                        score=final_score,
                    )
                )

        scored.sort(key=lambda item: item.score, reverse=True)

        return [self._to_source(item) for item in scored[:top_k]]

    def _to_source(self, item: HybridScore) -> SourceChunk:
        reason = (
            f"hybrid score={item.score:.3f}; "
            f"BM25-like lexical={item.lexical_score:.3f}; "
            f"vector similarity={item.vector_score:.3f}"
        )
        return SourceChunk(
            chunk_id=item.chunk.id,
            document_id=item.chunk.document_id,
            document_title=item.chunk.document_title,
            chunk_index=item.chunk.chunk_index,
            score=round(item.score, 4),
            lexical_score=round(item.lexical_score, 4),
            vector_score=round(item.vector_score, 4),
            rank_reason=reason,
            text=item.chunk.text[:900],
        )

    def _lexical_score(self, query_terms: set[str], text: str) -> float:
        text_terms = self._tokenize(text)
        if not query_terms or not text_terms:
            return 0.0

        overlap = query_terms.intersection(text_terms)
        if not overlap:
            return 0.0

        precision = len(overlap) / max(len(query_terms), 1)
        coverage = len(overlap) / math.sqrt(max(len(text_terms), 1))
        return min(1.0, precision + coverage)

    @staticmethod
    def _vector_score(query_embedding: list[float], embedding_json: str | None) -> float:
        if not embedding_json:
            return 0.0
        try:
            chunk_embedding = json.loads(embedding_json)
        except json.JSONDecodeError:
            return 0.0

        dot = sum(a * b for a, b in zip(query_embedding, chunk_embedding))
        query_norm = math.sqrt(sum(a * a for a in query_embedding)) or 1.0
        chunk_norm = math.sqrt(sum(b * b for b in chunk_embedding)) or 1.0
        cosine = dot / (query_norm * chunk_norm)
        return max(0.0, min(1.0, (cosine + 1.0) / 2.0))

    @staticmethod
    def _tokenize(text: str) -> set[str]:
        tokens = re.findall(r"[a-zа-яё0-9]{3,}", text.lower())
        stop_words = {
            "что", "как", "для", "или", "это", "the", "and", "are", "with", "from",
            "какой", "какая", "какие", "году", "будет", "есть", "мне", "про",
        }
        return {token for token in tokens if token not in stop_words}
