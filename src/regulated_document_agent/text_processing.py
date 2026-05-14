# Code produced by Thomas Serdioukov.

from __future__ import annotations

import re

from .models import DocumentChunk, DocumentInput


def extract_text(document: DocumentInput) -> str:
    """Extract text from plain text files, with a placeholder PDF path for Phase 2."""
    if document.content_type in {"text/plain", "application/octet-stream"} or document.filename.endswith(".txt"):
        return document.content.decode("utf-8", errors="replace")

    if document.filename.endswith(".pdf") or document.content_type == "application/pdf":
        return (
            "[PDF extraction placeholder]\n"
            "Install a PDF parser such as pypdf or pdfplumber for production extraction.\n"
            + document.content.decode("utf-8", errors="ignore")
        )

    return document.content.decode("utf-8", errors="replace")


def chunk_text(text: str, max_words: int = 90, overlap_words: int = 15) -> list[DocumentChunk]:
    words = re.findall(r"\S+", text)
    if not words:
        return []

    chunks: list[DocumentChunk] = []
    step = max(max_words - overlap_words, 1)
    for index, start in enumerate(range(0, len(words), step)):
        chunk_words = words[start : start + max_words]
        if not chunk_words:
            continue
        chunks.append(
            DocumentChunk(
                chunk_id=f"chunk-{index + 1}",
                text=" ".join(chunk_words),
                index=index,
            )
        )
        if start + max_words >= len(words):
            break
    return chunks
