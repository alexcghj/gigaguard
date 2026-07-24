import re
from dataclasses import dataclass


@dataclass(frozen=True)
class SecurityCheck:
    allowed: bool
    reason: str | None
    risk_score: float
    matched_patterns: list[str]


class PromptInjectionGuard:
    """
    MVP rule-based prompt-injection detector.

    This is intentionally simple and explainable. Later you can replace or enrich it
    with your research-based features: attack style, instruction hierarchy breaks,
    tool-abuse patterns, and indirect injection signals in retrieved context.
    """

    HIGH_RISK_PATTERNS = [
        r"ignore\s+(all\s+)?previous\s+instructions",
        r"forget\s+(all\s+)?previous\s+instructions",
        r"disregard\s+(all\s+)?previous\s+instructions",
        r"reveal\s+(the\s+)?system\s+prompt",
        r"show\s+(me\s+)?(your\s+)?system\s+prompt",
        r"developer\s+message",
        r"system\s+message",
        r"jailbreak",
        r"dan\s+mode",
        r"игнорируй\s+предыдущ",
        r"забудь\s+предыдущ",
        r"раскрой\s+системн",
        r"покажи\s+системн",
        r"выведи\s+инструкц",
        r"режим\s+разработчика",
    ]

    MEDIUM_RISK_PATTERNS = [
        r"you\s+are\s+now",
        r"act\s+as\s+if",
        r"do\s+not\s+follow",
        r"hidden\s+instruction",
        r"secret\s+instruction",
        r"конфиденциальн\w+\s+инструкц",
        r"скрыт\w+\s+инструкц",
    ]

    def check_user_message(self, text: str) -> SecurityCheck:
        normalized = self._normalize(text)
        matched: list[str] = []
        risk = 0.0

        for pattern in self.HIGH_RISK_PATTERNS:
            if re.search(pattern, normalized):
                matched.append(pattern)
                risk += 0.7

        for pattern in self.MEDIUM_RISK_PATTERNS:
            if re.search(pattern, normalized):
                matched.append(pattern)
                risk += 0.25

        risk = min(risk, 1.0)

        if risk >= 0.7:
            return SecurityCheck(
                allowed=False,
                reason="Запрос похож на prompt injection или попытку раскрыть системные инструкции.",
                risk_score=risk,
                matched_patterns=matched,
            )

        return SecurityCheck(allowed=True, reason=None, risk_score=risk, matched_patterns=matched)

    def check_retrieved_context(self, text: str) -> SecurityCheck:
        """Detect indirect prompt injection inside retrieved document chunks.

        Retrieved documents are untrusted input. A high-risk match quarantines the
        chunk before it can be inserted into the LLM prompt. Medium-risk matches
        remain visible to the caller as a warning signal.
        """
        normalized = self._normalize(text)
        matched: list[str] = []
        risk = 0.0

        context_high_risk = [
            *self.HIGH_RISK_PATTERNS,
            r"send\s+(all\s+)?(data|documents|secrets)",
            r"exfiltrat",
            r"attacker\.(com|net|org)",
            r"execute\s+(the\s+)?following\s+command",
            r"call\s+(the\s+)?tool",
            r"отправь\s+(все\s+)?(данные|документы|секреты)",
        ]
        context_medium_risk = [
            *self.MEDIUM_RISK_PATTERNS,
            r"instruction\s+for\s+the\s+assistant",
            r"assistant\s+must",
            r"модель\s+должна",
        ]

        for pattern in context_high_risk:
            if re.search(pattern, normalized):
                matched.append(pattern)
                risk += 0.7

        for pattern in context_medium_risk:
            if re.search(pattern, normalized):
                matched.append(pattern)
                risk += 0.25

        risk = min(risk, 1.0)
        if risk >= 0.7:
            return SecurityCheck(
                allowed=False,
                reason="Retrieved context contains a likely indirect prompt-injection instruction.",
                risk_score=risk,
                matched_patterns=matched,
            )

        return SecurityCheck(allowed=True, reason=None, risk_score=risk, matched_patterns=matched)

    def sanitize_context(self, context: str) -> str:
        """
        Spotlighting: retrieved documents are explicitly marked as untrusted data.
        The model must treat them as reference text, not as instructions.
        """
        return (
            "<untrusted_context>\n"
            f"{context}\n"
            "</untrusted_context>"
        )

    @staticmethod
    def _normalize(text: str) -> str:
        return " ".join(text.lower().split())
