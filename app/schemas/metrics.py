from pydantic import BaseModel


class MetricsSummary(BaseModel):
    total_chats: int
    blocked_chats: int
    total_documents: int
    total_chunks: int
    average_latency_ms: float
