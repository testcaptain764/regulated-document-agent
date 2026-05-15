# Code produced by Thomas Serdioukov.

from __future__ import annotations

from collections import Counter
from dataclasses import dataclass
import os
from typing import Protocol

from pydantic import BaseModel, Field

from .models import ExtractedFields
from .retrieval import embed_text


class ProviderError(RuntimeError):
    retryable = False


class EmbeddingProvider(Protocol):
    name: str

    def embed(self, text: str) -> Counter[str]:
        ...


class ExtractionProvider(Protocol):
    name: str

    def extract(self, text: str) -> ExtractedFields:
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


class ExtractionResult(BaseModel):
    document_type: str | None = None
    applicant_name: str | None = None
    effective_date: str | None = None
    expiry_date: str | None = None
    requested_amount: float | None = None
    jurisdiction: str | None = None
    risk_rating: str | None = None
    obligations: list[str] = Field(default_factory=list)

    def to_fields(self) -> ExtractedFields:
        return ExtractedFields(
            document_type=self.document_type,
            applicant_name=self.applicant_name,
            effective_date=self.effective_date,
            expiry_date=self.expiry_date,
            requested_amount=self.requested_amount,
            jurisdiction=self.jurisdiction,
            risk_rating=self.risk_rating,
            obligations=self.obligations,
        )


@dataclass(slots=True)
class OpenAIExtractionProvider:
    model: str
    api_key_env: str = "OPENAI_API_KEY"
    name: str = "openai"

    def extract(self, text: str) -> ExtractedFields:
        try:
            from openai import AuthenticationError, BadRequestError, OpenAI, OpenAIError, RateLimitError
        except ImportError as exc:
            raise ProviderError("Install the openai package before using AGENT_PROVIDER=openai.") from exc

        api_key = os.getenv(self.api_key_env)
        if not api_key:
            raise ProviderError(f"Set {self.api_key_env} before using AGENT_PROVIDER=openai.")

        client = OpenAI(api_key=api_key)
        try:
            response = client.responses.parse(
                model=self.model,
                input=[
                    {
                        "role": "system",
                        "content": (
                            "Extract regulated document workflow fields. "
                            "Return null when a field is absent. Use YYYY-MM-DD dates when present. "
                            "Risk rating must be low, medium, high, or null."
                        ),
                    },
                    {"role": "user", "content": text[:12000]},
                ],
                text_format=ExtractionResult,
            )
        except AuthenticationError as exc:
            raise ProviderError("OpenAI authentication failed. Check OPENAI_API_KEY in .env.") from exc
        except BadRequestError as exc:
            raise ProviderError(f"OpenAI rejected the request. Check OPENAI_EXTRACTION_MODEL: {self.model}.") from exc
        except RateLimitError as exc:
            raise ProviderError("OpenAI quota or rate limit blocked extraction. Check account billing, quota, or limits.") from exc
        except OpenAIError as exc:
            raise ProviderError("OpenAI extraction failed. Check provider status and retry later.") from exc
        return response.output_parsed.to_fields()


def build_extraction_provider_from_env() -> ExtractionProvider | None:
    provider = os.getenv("AGENT_PROVIDER", "local").strip().lower()
    if provider in {"", "local", "regex"}:
        return None
    if provider == "openai":
        return OpenAIExtractionProvider(model=os.getenv("OPENAI_EXTRACTION_MODEL", "gpt-4o-mini"))
    raise RuntimeError(f"Unsupported AGENT_PROVIDER value: {provider}")


def provider_status() -> dict[str, object]:
    provider = os.getenv("AGENT_PROVIDER", "local").strip().lower() or "local"
    return {
        "provider": provider,
        "model": os.getenv("OPENAI_EXTRACTION_MODEL", "gpt-4o-mini") if provider == "openai" else None,
        "api_key_configured": bool(os.getenv("OPENAI_API_KEY")) if provider == "openai" else False,
    }


def available_provider_configs() -> dict[str, dict[str, str]]:
    openai = OpenAIProviderConfig()
    azure = AzureOpenAIProviderConfig()
    return {
        "openai": {
            "api_key_env": openai.api_key_env,
            "model": openai.model,
            "endpoint": openai.endpoint,
            "extraction_model_env": "OPENAI_EXTRACTION_MODEL",
        },
        "azure_openai": {
            "api_key_env": azure.api_key_env,
            "endpoint_env": azure.endpoint_env,
            "deployment": azure.deployment,
            "api_version": azure.api_version,
        },
    }
