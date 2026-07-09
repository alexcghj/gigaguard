from app.services.llm.base import LLMClient


class MockLLMClient(LLMClient):
    async def ask(self, prompt: str) -> str:
        lowered = prompt.lower()

        if "командиров" in lowered and "5000" in lowered:
            return (
                "По найденному контексту лимит на командировочные расходы в 2026 году "
                "составляет 5000 рублей в день. Исключения нужно согласовывать с руководителем."
            )

        return (
            "[MOCK MODE] Я получил запрос и сформировал тестовый ответ. "
            "Чтобы использовать реальный GigaChat, установи APP_LLM_PROVIDER=gigachat "
            "и добавь GIGACHAT_CREDENTIALS в .env."
        )
