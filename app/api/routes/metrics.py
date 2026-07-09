from fastapi import APIRouter, Depends
from sqlalchemy import func, select
from sqlalchemy.ext.asyncio import AsyncSession

from app.db.models import ChatLog, Document, DocumentChunk
from app.db.session import get_session
from app.schemas.metrics import MetricsSummary

router = APIRouter(prefix="/metrics", tags=["metrics"])


@router.get("/summary", response_model=MetricsSummary)
async def metrics_summary(session: AsyncSession = Depends(get_session)) -> MetricsSummary:
    total_chats = await session.scalar(select(func.count(ChatLog.id))) or 0
    blocked_chats = await session.scalar(select(func.count(ChatLog.id)).where(ChatLog.blocked.is_(True))) or 0
    total_documents = await session.scalar(select(func.count(Document.id))) or 0
    total_chunks = await session.scalar(select(func.count(DocumentChunk.id))) or 0
    average_latency = await session.scalar(select(func.avg(ChatLog.latency_ms))) or 0.0

    return MetricsSummary(
        total_chats=total_chats,
        blocked_chats=blocked_chats,
        total_documents=total_documents,
        total_chunks=total_chunks,
        average_latency_ms=round(float(average_latency), 2),
    )
