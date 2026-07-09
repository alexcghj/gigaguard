import json

from sqlalchemy.ext.asyncio import AsyncSession

from app.core.config import settings
from app.db.models import Document, DocumentChunk
from app.services.embeddings import get_embedding_client
from app.services.rag.chunker import TextChunker


class DocumentIngestor:
    def __init__(self) -> None:
        self.chunker = TextChunker(
            chunk_size=settings.rag_chunk_size,
            overlap=settings.rag_chunk_overlap,
        )

    async def ingest_text(
        self,
        session: AsyncSession,
        *,
        title: str,
        text: str,
        source: str | None = None,
        metadata: dict | None = None,
    ) -> tuple[Document, int]:
        chunks = self.chunker.split(text)
        embeddings = await get_embedding_client().embed_texts(chunks) if chunks else []

        document = Document(
            title=title,
            source=source,
            metadata_json=json.dumps(metadata or {}, ensure_ascii=False),
        )
        session.add(document)
        await session.flush()

        for index, chunk_text in enumerate(chunks):
            embedding = embeddings[index] if index < len(embeddings) else []
            session.add(
                DocumentChunk(
                    document_id=document.id,
                    document_title=document.title,
                    chunk_index=index,
                    text=chunk_text,
                    embedding_json=json.dumps(embedding),
                    retrieval_backend=settings.app_search_backend,
                    token_estimate=self.chunker.estimate_tokens(chunk_text),
                )
            )

        await session.commit()
        await session.refresh(document)
        return document, len(chunks)
