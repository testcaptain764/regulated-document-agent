# Code produced by Thomas Serdioukov.

from __future__ import annotations

from collections import Counter
from dataclasses import dataclass
from typing import Protocol

from .retrieval import embed_text


class EmbeddingProvider(Protocol):
    name: str

    def embed(self, text: str) -> Counter[str]:
        ...


class ExtractionProvider(Protocol):
    name: str

    def extract(self, text: str) -> dict[str, object]:
        ...


@dataclass(slots=True)
class LocalEmbeddingProvider:
    name: str = "local-bag-of-words"

    def embed(self, text: str) -> Counter[str]:
        return embed_text(text)


@dataclass(slots=True)
class OpenAIProviderConfig:
    api_key_env: str = "OPENAI_API_KEY"
    model: str = "text-embedding-3-small"
    endpoint: str = "https://api.openai.com/v1"


@dataclass(slots=True)
class AzureOpenAIProviderConfig:
    api_key_env: str = "AZURE_OPENAI_API_KEY"
    endpoint_env: str = "AZURE_OPENAI_ENDPOINT"
    deployment: str = "text-embedding-3-small"
    api_version: str = "2024-02-01"


def available_provider_configs() -> dict[str, dict[str, str]]:
    openai = OpenAIProviderConfig()
    azure = AzureOpenAIProviderConfig()
    return {
        "openai": {
            "api_key_env": openai.api_key_env,
            "model": openai.model,
            "endpoint": openai.endpoint,
        },
        "azure_openai": {
            "api_key_env": azure.api_key_env,
            "endpoint_env": azure.endpoint_env,
            "deployment": azure.deployment,
            "api_version": azure.api_version,
        },
    }

