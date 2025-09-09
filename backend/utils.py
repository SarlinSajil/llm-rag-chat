import re
from typing import Iterable


SENTENCE_SPLIT_REGEX = re.compile(r"(?<=[.!?])\s+")


def chunk_text(text: str, max_tokens: int = 500) -> list[str]:
    # naive splitter by paragraphs then fallback by length
    paras = [p.strip() for p in re.split(r"\n\s*\n", text) if p.strip()]
    chunks: list[str] = []
    for p in paras:
        if len(p) < 2000:
            chunks.append(p)
        else:
            # simple slicing for very long paras
            for i in range(0, len(p), 1500):
                chunks.append(p[i:i+1500])
    return chunks


def extract_text(file_bytes: bytes, mime_type: str) -> str:
    if mime_type in ("application/pdf",):
        from pypdf import PdfReader
        import io
        reader = PdfReader(io.BytesIO(file_bytes))
        return "\n\n".join(page.extract_text() or "" for page in reader.pages)
    if mime_type in ("text/plain",):
        return file_bytes.decode("utf-8", errors="ignore")
    if mime_type in ("application/vnd.openxmlformats-officedocument.wordprocessingml.document",):
        from docx import Document as Docx
        import io
        doc = Docx(io.BytesIO(file_bytes))
        return "\n\n".join(p.text for p in doc.paragraphs)
    # fallback
    return file_bytes.decode("utf-8", errors="ignore")