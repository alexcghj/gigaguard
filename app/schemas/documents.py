from datetime import datetime
from typing import Any

from pydantic import BaseModel, Field


class IngestTextRequest(BaseModel):
    title: str = Field(..., min_length=1, max_length=255)
    text: str = Field(..., min_length=1)
    source: str | None = Field(default=None, max_length=512)
    metadata: dict[str, Any] = Field(default_factory=dict)


class IngestResponse(BaseModel):
    document_id: str
    title: str
    chunks_count: int
    status: str


class DocumentSummary(BaseModel):
    id: str
    title: str
    source: str | None
    created_at: datetime
    chunks_count: int


class DocumentDetail(BaseModel):
    id: str
    title: str
    source: str | None
    created_at: datetime
    chunks: list[str]
