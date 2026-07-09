import math
import re
from dataclasses import dataclass

from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.config import settings
from app.db.models import DocumentChunk
from app.schemas.chat import SourceChunk


@dataclass(frozen=True)
class ScoredChunk:
    chunk: DocumentChunk
    score: float


class KeywordRetriever:
    """
    Lightweight RAG retriever for the MVP.

    It uses lexical overlap instead of embeddings so the project works immediately.
    Later replace this class with Elasticsearch hybrid search + GigaChat embeddings.
    """

    async def retrieve(self, session: AsyncSession, query: str, top_k: int | None = None) -> list[SourceChunk]:
        top_k = top_k or settings.rag_top_k
        query_terms = self._tokenize(query)

        if not query_terms:
            return []

        result = await session.execute(
            select(DocumentChunk)
            .order_by(DocumentChunk.created_at.desc())
            .limit(settings.rag_max_candidate_chunks)
        )
        chunks = list(result.scalars().all())

        scored: list[ScoredChunk] = []
        for chunk in chunks:
            score = self._score(query_terms, chunk.text)
            if score > 0:
                scored.append(ScoredChunk(chunk=chunk, score=score))

        scored.sort(key=lambda item: item.score, reverse=True)

        return [
            SourceChunk(
                chunk_id=item.chunk.id,
                document_id=item.chunk.document_id,
                document_title=item.chunk.document_title,
                chunk_index=item.chunk.chunk_index,
                score=round(item.score, 4),
                text=item.chunk.text[:700],
            )
            for item in scored[:top_k]
        ]

    def _score(self, query_terms: set[str], text: str) -> float:
        text_terms = self._tokenize(text)
        if not text_terms:
            return 0.0

        overlap = query_terms.intersection(text_terms)
        if not overlap:
            return 0.0

        precision = len(overlap) / max(len(query_terms), 1)
        coverage = len(overlap) / math.sqrt(max(len(text_terms), 1))
        return precision + coverage

    @staticmethod
    def _tokenize(text: str) -> set[str]:
        tokens = re.findall(r"[a-zа-яё0-9]{3,}", text.lower())
        stop_words = {
            "что", "как", "для", "или", "это", "the", "and", "are", "with", "from",
            "какой", "какая", "какие", "году", "будет", "есть", "мне", "про",
        }
        return {token for token in tokens if token not in stop_words}
