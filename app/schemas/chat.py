from pydantic import BaseModel, Field


class ChatRequest(BaseModel):
    message: str = Field(..., min_length=1, max_length=4000)
    use_rag: bool = True


class SourceChunk(BaseModel):
    chunk_id: str
    document_id: str
    document_title: str
    chunk_index: int
    score: float
    text: str
    lexical_score: float = 0.0
    vector_score: float = 0.0
    rank_reason: str | None = None


class ContextSecuritySummary(BaseModel):
    scanned_chunks: int = 0
    quarantined_chunks: int = 0
    warnings: list[str] = Field(default_factory=list)


class ChatResponse(BaseModel):
    answer: str
    blocked: bool = False
    reason: str | None = None
    sources: list[SourceChunk] = []
    latency_ms: float
    context_security: ContextSecuritySummary = Field(default_factory=ContextSecuritySummary)
