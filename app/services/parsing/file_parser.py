from __future__ import annotations

import csv
import io
from dataclasses import dataclass
from pathlib import Path

from bs4 import BeautifulSoup
from fastapi import UploadFile


@dataclass(frozen=True)
class ParsedFile:
    title: str
    text: str
    source: str
    metadata: dict[str, str | int]


async def parse_uploaded_file(file: UploadFile) -> ParsedFile:
    content = await file.read()
    filename = file.filename or "uploaded_document"
    suffix = Path(filename).suffix.lower()

    if suffix == ".pdf":
        text = _parse_pdf(content)
    elif suffix in {".md", ".markdown", ".txt"}:
        text = _decode_text(content)
    elif suffix in {".html", ".htm"}:
        text = _parse_html(content)
    elif suffix == ".csv":
        text = _parse_csv(content)
    elif suffix == ".xlsx":
        text = _parse_xlsx(content)
    else:
        raise ValueError("Unsupported file type. Supported: PDF, Markdown, HTML, CSV, XLSX, TXT.")

    text = text.strip()
    if not text:
        raise ValueError("Uploaded file does not contain extractable text.")

    return ParsedFile(
        title=Path(filename).stem,
        text=text,
        source=f"upload:{filename}",
        metadata={
            "filename": filename,
            "content_type": file.content_type or "unknown",
            "size_bytes": len(content),
            "extension": suffix or "none",
        },
    )


def _decode_text(content: bytes) -> str:
    for encoding in ("utf-8", "utf-8-sig", "cp1251", "latin-1"):
        try:
            return content.decode(encoding)
        except UnicodeDecodeError:
            continue
    return content.decode("utf-8", errors="ignore")


def _parse_html(content: bytes) -> str:
    soup = BeautifulSoup(_decode_text(content), "html.parser")
    for tag in soup(["script", "style", "noscript"]):
        tag.decompose()
    return soup.get_text("\n", strip=True)


def _parse_pdf(content: bytes) -> str:
    try:
        from pypdf import PdfReader
    except ImportError as exc:  # pragma: no cover
        raise RuntimeError("PDF parsing requires pypdf. Run: pip install -r requirements.txt") from exc

    reader = PdfReader(io.BytesIO(content))
    pages = []
    for index, page in enumerate(reader.pages):
        page_text = page.extract_text() or ""
        if page_text.strip():
            pages.append(f"[page {index + 1}]\n{page_text}")
    return "\n\n".join(pages)


def _parse_csv(content: bytes) -> str:
    raw = _decode_text(content)
    sample = raw[:4096]
    try:
        dialect = csv.Sniffer().sniff(sample)
        delimiter = dialect.delimiter
    except csv.Error:
        delimiter = ","

    try:
        import pandas as pd
    except ImportError as exc:  # pragma: no cover
        raise RuntimeError("CSV parsing requires pandas. Run: pip install -r requirements.txt") from exc

    dataframe = pd.read_csv(io.StringIO(raw), delimiter=delimiter)
    return _dataframe_to_text(dataframe)


def _parse_xlsx(content: bytes) -> str:
    try:
        import pandas as pd
    except ImportError as exc:  # pragma: no cover
        raise RuntimeError("XLSX parsing requires pandas and openpyxl. Run: pip install -r requirements.txt") from exc

    sheets = pd.read_excel(io.BytesIO(content), sheet_name=None)
    parts: list[str] = []
    for sheet_name, dataframe in sheets.items():
        parts.append(f"# Sheet: {sheet_name}\n{_dataframe_to_text(dataframe)}")
    return "\n\n".join(parts)


def _dataframe_to_text(dataframe) -> str:
    dataframe = dataframe.fillna("")
    rows = []
    for idx, row in dataframe.iterrows():
        values = [f"{column}: {row[column]}" for column in dataframe.columns if str(row[column]).strip()]
        if values:
            rows.append(f"row {idx + 1}: " + "; ".join(values))
    return "\n".join(rows)
