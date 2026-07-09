import logging

from app.core.config import settings
from app.services.llm.base import LLMClient

logger = logging.getLogger(__name__)


class GigaChatClient(LLMClient):
    async def ask(self, prompt: str) -> str:
        if not settings.gigachat_credentials:
            raise RuntimeError("GIGACHAT_CREDENTIALS is empty. Put your authorization key into .env")

        try:
            from gigachat import GigaChat
        except ImportError as exc:
            raise RuntimeError("Package 'gigachat' is not installed. Run: pip install -r requirements.txt") from exc

        async with GigaChat(
            credentials=settings.gigachat_credentials,
            scope=settings.gigachat_scope,
            verify_ssl_certs=settings.gigachat_verify_ssl_certs,
            timeout=float(settings.gigachat_timeout_seconds),
            max_retries=2,
        ) as client:
            response = await client.achat.create(prompt)

        return self._extract_text(response)

    @staticmethod
    def _extract_text(response) -> str:
        """Support the current SDK response shape and keep a fallback for compatibility."""
        try:
            message = response.messages[0]
            content = message.content

            if isinstance(content, str):
                return content

            if isinstance(content, list):
                parts: list[str] = []
                for part in content:
                    text = getattr(part, "text", None)
                    if text:
                        parts.append(text)
                if parts:
                    return "".join(parts)

            return str(content)
        except Exception as exc:  # pragma: no cover - depends on external SDK response
            logger.exception("Cannot parse GigaChat response")
            raise RuntimeError(f"Cannot parse GigaChat response: {exc}") from exc
