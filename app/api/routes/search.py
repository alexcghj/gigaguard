from __future__ import annotations

import re

from fastapi import APIRouter, Depends, Query
from sqlalchemy.ext.asyncio import AsyncSession

from app.db.session import get_session
from app.services.search import HybridRetriever

router = APIRouter(prefix="/search", tags=["search"])
retriever = HybridRetriever()


@router.get("/debug")
async def debug_search(
    q: str = Query(..., min_length=1, max_length=500),
    top_k: int = Query(5, ge=1, le=10),
    session: AsyncSession = Depends(get_session),
) -> dict:
    """Return ranked local hybrid retrieval results with score explanations."""
    sources = await retriever.retrieve(session, q, top_k=top_k)
    query_terms = _terms(q)

    return {
        "query": q,
        "top_k": top_k,
        "retriever": "local hybrid retrieval",
        "formula": "hybrid = 0.45 * BM25-like lexical + 0.55 * vector cosine similarity",
        "results": [
            {
                "rank": index + 1,
                "document_id": source.document_id,
                "chunk_id": source.chunk_id,
                "document_title": source.document_title,
                "chunk_index": source.chunk_index,
                "hybrid_score": source.score,
                "bm25_like_score": source.lexical_score,
                "vector_score": source.vector_score,
                "matched_terms": sorted(query_terms.intersection(_terms(source.text))),
                "explanation": source.rank_reason,
                "preview": source.text[:420],
            }
            for index, source in enumerate(sources)
        ],
    }


def _terms(text: str) -> set[str]:
    return set(re.findall(r"[a-zа-яё0-9]{3,}", text.lower()))
