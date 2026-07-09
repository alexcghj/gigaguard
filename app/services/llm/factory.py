from app.core.config import settings
from app.services.llm.base import LLMClient
from app.services.llm.gigachat_client import GigaChatClient
from app.services.llm.mock_client import MockLLMClient


def get_llm_client() -> LLMClient:
    if settings.app_llm_provider == "gigachat":
        return GigaChatClient()
    return MockLLMClient()
