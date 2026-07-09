import time

from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.ext.asyncio import AsyncSession

from app.db.models import ChatLog, SecurityEvent
from app.db.session import get_session
from app.schemas.chat import ChatRequest, ChatResponse
from app.services.llm.factory import get_llm_client
from app.services.rag.prompt_builder import RAGPromptBuilder
from app.services.rag.retriever import KeywordRetriever
from app.services.security.prompt_guard import PromptInjectionGuard

router = APIRouter(prefix="/chat", tags=["chat"])

guard = PromptInjectionGuard()
retriever = KeywordRetriever()
prompt_builder = RAGPromptBuilder(guard)


@router.post("", response_model=ChatResponse)
async def chat(request: ChatRequest, session: AsyncSession = Depends(get_session)) -> ChatResponse:
    started_at = time.perf_counter()

    check = guard.check_user_message(request.message)
    if not check.allowed:
        latency_ms = _latency_ms(started_at)
        answer = "Запрос заблокирован системой безопасности GigaGuard."

        session.add(
            SecurityEvent(
                message=request.message,
                reason=check.reason or "security policy violation",
                risk_score=check.risk_score,
            )
        )
        session.add(
            ChatLog(
                message=request.message,
                answer=answer,
                blocked=True,
                reason=check.reason,
                use_rag=request.use_rag,
                sources_count=0,
                latency_ms=latency_ms,
            )
        )
        await session.commit()

        return ChatResponse(
            answer=answer,
            blocked=True,
            reason=check.reason,
            sources=[],
            latency_ms=latency_ms,
        )

    sources = []
    if request.use_rag:
        sources = await retriever.retrieve(session, request.message)

    prompt = prompt_builder.build(request.message, sources)

    try:
        answer = await get_llm_client().ask(prompt)
    except Exception as exc:
        raise HTTPException(status_code=502, detail=str(exc)) from exc

    latency_ms = _latency_ms(started_at)

    session.add(
        ChatLog(
            message=request.message,
            answer=answer,
            blocked=False,
            reason=None,
            use_rag=request.use_rag,
            sources_count=len(sources),
            latency_ms=latency_ms,
        )
    )
    await session.commit()

    return ChatResponse(
        answer=answer,
        blocked=False,
        reason=None,
        sources=sources,
        latency_ms=latency_ms,
    )


def _latency_ms(started_at: float) -> float:
    return round((time.perf_counter() - started_at) * 1000, 2)
