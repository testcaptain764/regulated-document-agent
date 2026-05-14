# Code produced by Thomas Serdioukov.

from __future__ import annotations

import math
import re
from collections import Counter

from .models import DocumentChunk


TOKEN_PATTERN = re.compile(r"[a-zA-Z][a-zA-Z0-9_-]+")


def tokenize(text: str) -> list[str]:
    return [token.lower() for token in TOKEN_PATTERN.findall(text)]


def embed_text(text: str) -> Counter[str]:
    return Counter(tokenize(text))


def cosine_similarity(left: Counter[str], right: Counter[str]) -> float:
    if not left or not right:
        return 0.0
    numerator = sum(left[token] * right.get(token, 0) for token in left)
    left_norm = math.sqrt(sum(value * value for value in left.values()))
    right_norm = math.sqrt(sum(value * value for value in right.values()))
    return numerator / (left_norm * right_norm) if left_norm and right_norm else 0.0


class InMemoryVectorStore:
    def __init__(self) -> None:
        self._records: list[tuple[DocumentChunk, Counter[str]]] = []

    def add_chunks(self, chunks: list[DocumentChunk]) -> None:
        for chunk in chunks:
            self._records.append((chunk, embed_text(chunk.text)))

    def search(self, query: str, limit: int = 4) -> list[DocumentChunk]:
        query_embedding = embed_text(query)
        scored: list[DocumentChunk] = []
        for chunk, embedding in self._records:
            scored.append(
                DocumentChunk(
                    chunk_id=chunk.chunk_id,
                    text=chunk.text,
                    index=chunk.index,
                    score=round(cosine_similarity(query_embedding, embedding), 4),
                )
            )
        return sorted(scored, key=lambda item: item.score, reverse=True)[:limit]
