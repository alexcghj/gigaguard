from __future__ import annotations

import re

from app.services.llm.base import LLMClient


class MockLLMClient(LLMClient):
    """Deterministic local LLM substitute for development and demos.

    It reads the RAG prompt, extracts the untrusted context and the user question,
    and returns a source-grounded answer for the demo knowledge base. This makes
    the app testable without GigaChat credentials while preserving the production
    API contract.
    """

    async def ask(self, prompt: str) -> str:
        question = self._extract_question(prompt)
        context = self._extract_context(prompt)
        lowered = f"{question}\n{context}".lower()

        if "контекст не найден" in lowered or not context.strip():
            return (
                "I do not have enough indexed context to answer this confidently. "
                "Load the demo knowledge base or upload a document, then ask again."
            )

        if self._contains_any(lowered, ["travel reimbursement", "business travel", "командиров", "reimbursement limit"]):
            domestic = self._find_amount(context, r"domestic[^.]{0,160}?(\d{1,3}(?:,\d{3})*)\s*RUB") or "150,000 RUB"
            international = self._find_amount(context, r"international[^.]{0,180}?(\d{1,3}(?:,\d{3})*)\s*RUB") or "300,000 RUB"
            return (
                f"According to the indexed policy context, the 2026 domestic business travel "
                f"reimbursement limit is {domestic} per trip. International travel requires "
                f"prior approval and may be reimbursed up to {international} per trip. Claims "
                "should be submitted within 30 days after travel completion with receipts.\n\n"
                "Sources: Travel Policy 2026.pdf; Finance Policies v2.1.pdf."
            )

        if self._contains_any(lowered, ["meal", "allowance", "питани", "суточ"]):
            allowance = self._find_amount(context, r"meal[^.]{0,160}?(\d{1,3}(?:,\d{3})*)\s*RUB") or "5,000 RUB"
            return (
                f"The indexed policy states that the meal allowance is {allowance} per day. "
                "Receipts or the required per diem form should be attached where applicable.\n\n"
                "Sources: Travel Policy 2026.pdf; Expense Categories 2026.xlsx."
            )

        if self._contains_any(lowered, ["submit", "submission", "request", "portal", "reimbursement", "подать", "заявк"]):
            return (
                "To submit a reimbursement request, open the internal HR portal, choose Expenses, "
                "attach receipts, select the travel project code, and send the request for manager "
                "approval. The request should include trip dates, destination, category, amount, "
                "and receipt files.\n\nSources: HR Reimbursement Guide.md."
            )

        snippet = self._first_sentence(context)
        return (
            "Based on the indexed context, the most relevant information is: "
            f"{snippet}\n\nSources: top-ranked retrieved chunks."
        )

    @staticmethod
    def _extract_question(prompt: str) -> str:
        match = re.search(r"Вопрос пользователя:\s*(.+)\s*$", prompt, re.S)
        return match.group(1).strip() if match else prompt[-500:]

    @staticmethod
    def _extract_context(prompt: str) -> str:
        match = re.search(r"<untrusted_context>\s*(.*?)\s*</untrusted_context>", prompt, re.S)
        return match.group(1).strip() if match else ""

    @staticmethod
    def _contains_any(text: str, keywords: list[str]) -> bool:
        return any(keyword in text for keyword in keywords)

    @staticmethod
    def _find_amount(text: str, pattern: str) -> str | None:
        match = re.search(pattern, text, re.I | re.S)
        if not match:
            return None
        return f"{match.group(1)} RUB"

    @staticmethod
    def _first_sentence(text: str) -> str:
        clean = " ".join(text.split())
        sentences = re.split(r"(?<=[.!?])\s+", clean)
        return sentences[0][:320] if sentences else clean[:320]
