import re


class TextChunker:
    def __init__(self, chunk_size: int = 900, overlap: int = 150):
        if overlap >= chunk_size:
            raise ValueError("overlap must be smaller than chunk_size")
        self.chunk_size = chunk_size
        self.overlap = overlap

    def split(self, text: str) -> list[str]:
        cleaned = self._clean(text)
        if not cleaned:
            return []

        chunks: list[str] = []
        start = 0

        while start < len(cleaned):
            end = min(start + self.chunk_size, len(cleaned))
            chunk = cleaned[start:end].strip()

            if chunk:
                chunks.append(chunk)

            if end == len(cleaned):
                break

            start = max(0, end - self.overlap)

        return chunks

    @staticmethod
    def estimate_tokens(text: str) -> int:
        # Rough estimate: for Russian/English text 1 token ~= 3-4 chars.
        return max(1, len(text) // 4)

    @staticmethod
    def _clean(text: str) -> str:
        text = re.sub(r"\s+", " ", text)
        return text.strip()
