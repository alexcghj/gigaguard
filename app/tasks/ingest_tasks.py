import asyncio

from app.db.session import AsyncSessionLocal, init_db
from app.services.rag.ingestor import DocumentIngestor
from app.tasks.celery_app import celery_app


@celery_app.task(name="gigaguard.ingest_text_document")
def ingest_text_document_task(title: str, text: str, source: str | None = None, metadata: dict | None = None) -> dict:
    return asyncio.run(_ingest(title=title, text=text, source=source, metadata=metadata or {}))


async def _ingest(title: str, text: str, source: str | None, metadata: dict) -> dict:
    await init_db()
    async with AsyncSessionLocal() as session:
        document, chunks_count = await DocumentIngestor().ingest_text(
            session,
            title=title,
            text=text,
            source=source,
            metadata=metadata,
        )
        return {
            "document_id": document.id,
            "title": document.title,
            "chunks_count": chunks_count,
            "status": "indexed",
        }
