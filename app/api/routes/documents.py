from fastapi import APIRouter, Depends, File, HTTPException, UploadFile
from sqlalchemy import delete, func, select
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy.orm import selectinload

from app.db.models import Document, DocumentChunk
from app.db.session import get_session
from app.schemas.documents import DocumentDetail, DocumentSummary, IngestResponse, IngestTextRequest
from app.services.parsing import parse_uploaded_file
from app.services.rag.ingestor import DocumentIngestor

router = APIRouter(prefix="/documents", tags=["documents"])

ingestor = DocumentIngestor()


@router.post("/ingest/text", response_model=IngestResponse)
async def ingest_text(request: IngestTextRequest, session: AsyncSession = Depends(get_session)) -> IngestResponse:
    document, chunks_count = await ingestor.ingest_text(
        session,
        title=request.title,
        text=request.text,
        source=request.source,
        metadata=request.metadata,
    )

    return IngestResponse(
        document_id=document.id,
        title=document.title,
        chunks_count=chunks_count,
        status="indexed",
    )


@router.post("/upload", response_model=IngestResponse)
async def upload_document(
    file: UploadFile = File(...),
    session: AsyncSession = Depends(get_session),
) -> IngestResponse:
    try:
        parsed = await parse_uploaded_file(file)
    except ValueError as exc:
        raise HTTPException(status_code=400, detail=str(exc)) from exc
    except RuntimeError as exc:
        raise HTTPException(status_code=500, detail=str(exc)) from exc

    document, chunks_count = await ingestor.ingest_text(
        session,
        title=parsed.title,
        text=parsed.text,
        source=parsed.source,
        metadata=parsed.metadata,
    )

    return IngestResponse(
        document_id=document.id,
        title=document.title,
        chunks_count=chunks_count,
        status="indexed",
    )


@router.get("", response_model=list[DocumentSummary])
async def list_documents(session: AsyncSession = Depends(get_session)) -> list[DocumentSummary]:
    result = await session.execute(
        select(Document, func.count(DocumentChunk.id))
        .outerjoin(DocumentChunk, DocumentChunk.document_id == Document.id)
        .group_by(Document.id)
        .order_by(Document.created_at.desc())
    )

    return [
        DocumentSummary(
            id=document.id,
            title=document.title,
            source=document.source,
            created_at=document.created_at,
            chunks_count=chunks_count,
        )
        for document, chunks_count in result.all()
    ]


@router.get("/{document_id}", response_model=DocumentDetail)
async def get_document(document_id: str, session: AsyncSession = Depends(get_session)) -> DocumentDetail:
    result = await session.execute(
        select(Document)
        .where(Document.id == document_id)
        .options(selectinload(Document.chunks))
    )
    document = result.scalar_one_or_none()

    if document is None:
        raise HTTPException(status_code=404, detail="Document not found")

    chunks = [chunk.text for chunk in sorted(document.chunks, key=lambda item: item.chunk_index)]

    return DocumentDetail(
        id=document.id,
        title=document.title,
        source=document.source,
        created_at=document.created_at,
        chunks=chunks,
    )


@router.delete("/{document_id}")
async def delete_document(document_id: str, session: AsyncSession = Depends(get_session)) -> dict:
    result = await session.execute(select(Document).where(Document.id == document_id))
    document = result.scalar_one_or_none()

    if document is None:
        raise HTTPException(status_code=404, detail="Document not found")

    await session.execute(delete(Document).where(Document.id == document_id))
    await session.commit()
    return {"status": "deleted", "document_id": document_id, "title": document.title}
