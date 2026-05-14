# Code produced by Thomas Serdioukov.

from __future__ import annotations

from dataclasses import dataclass, field
from datetime import datetime, timezone
from enum import Enum
from typing import Any
from uuid import uuid4


class ReviewDecision(str, Enum):
    APPROVED = "approved"
    NEEDS_REVIEW = "needs_review"
    REJECTED = "rejected"


@dataclass(slots=True)
class DocumentInput:
    filename: str
    content: bytes
    content_type: str = "text/plain"


@dataclass(slots=True)
class DocumentChunk:
    chunk_id: str
    text: str
    index: int
    score: float = 0.0


@dataclass(slots=True)
class ExtractedFields:
    document_type: str | None = None
    applicant_name: str | None = None
    effective_date: str | None = None
    expiry_date: str | None = None
    requested_amount: float | None = None
    jurisdiction: str | None = None
    risk_rating: str | None = None
    obligations: list[str] = field(default_factory=list)

    def as_dict(self) -> dict[str, Any]:
        return {
            "document_type": self.document_type,
            "applicant_name": self.applicant_name,
            "effective_date": self.effective_date,
            "expiry_date": self.expiry_date,
            "requested_amount": self.requested_amount,
            "jurisdiction": self.jurisdiction,
            "risk_rating": self.risk_rating,
            "obligations": self.obligations,
        }


@dataclass(slots=True)
class ValidationIssue:
    field: str
    severity: str
    message: str


@dataclass(slots=True)
class WorkflowState:
    document: DocumentInput
    document_id: str = field(default_factory=lambda: str(uuid4()))
    received_at: datetime = field(default_factory=lambda: datetime.now(timezone.utc))
    raw_text: str = ""
    chunks: list[DocumentChunk] = field(default_factory=list)
    retrieved_context: list[DocumentChunk] = field(default_factory=list)
    extracted: ExtractedFields = field(default_factory=ExtractedFields)
    validation_issues: list[ValidationIssue] = field(default_factory=list)
    confidence: float = 0.0
    decision: ReviewDecision = ReviewDecision.NEEDS_REVIEW
    audit_events: list[dict[str, Any]] = field(default_factory=list)

    def add_event(self, event_type: str, details: dict[str, Any] | None = None) -> None:
        self.audit_events.append(
            {
                "event_type": event_type,
                "occurred_at": datetime.now(timezone.utc).isoformat(),
                "details": details or {},
            }
        )
