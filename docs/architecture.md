# Architecture

```text
Client
  |
  v
FastAPI
  |-- /chat
  |     |-- PromptInjectionGuard
  |     |-- KeywordRetriever, later Elasticsearch + embeddings
  |     |-- RAGPromptBuilder with spotlighting
  |     |-- GigaChatClient or MockLLMClient
  |
  |-- /documents/ingest/text
  |     |-- TextChunker
  |     |-- SQLAlchemy ORM
  |
  |-- /metrics/summary
        |-- ChatLog, SecurityEvent, Document stats

PostgreSQL / SQLite
Redis / Celery scaffold
Optional Elasticsearch / Kibana layer
```
