# Code produced by Thomas Serdioukov.

from __future__ import annotations

from datetime import date

from .models import ExtractedFields, ReviewDecision, ValidationIssue

REQUIRED_FIELDS = [
    "document_type",
    "applicant_name",
    "effective_date",
    "expiry_date",
    "requested_amount",
    "jurisdiction",
    "risk_rating",
]

SUPPORTED_JURISDICTIONS = {"Alberta", "British Columbia", "Ontario", "Saskatchewan"}
MAX_AUTO_APPROVE_AMOUNT = 250_000


def validate_fields(fields: ExtractedFields) -> list[ValidationIssue]:
    issues: list[ValidationIssue] = []
    data = fields.as_dict()

    for field_name in REQUIRED_FIELDS:
        value = data.get(field_name)
        if value is None or value == "" or value == []:
            issues.append(ValidationIssue(field_name, "error", "Required field is missing."))

    if fields.jurisdiction and fields.jurisdiction not in SUPPORTED_JURISDICTIONS:
        issues.append(
            ValidationIssue(
                "jurisdiction",
                "error",
                f"Jurisdiction must be one of: {', '.join(sorted(SUPPORTED_JURISDICTIONS))}.",
            )
        )

    if fields.requested_amount and fields.requested_amount > MAX_AUTO_APPROVE_AMOUNT:
        issues.append(
            ValidationIssue(
                "requested_amount",
                "warning",
                "Amount exceeds automatic approval threshold.",
            )
        )

    if fields.effective_date and fields.expiry_date:
        effective = date.fromisoformat(fields.effective_date)
        expiry = date.fromisoformat(fields.expiry_date)
        if expiry <= effective:
            issues.append(
                ValidationIssue(
                    "expiry_date",
                    "error",
                    "Expiry date must be after the effective date.",
                )
            )

    if fields.risk_rating and fields.risk_rating.lower() == "high":
        issues.append(
            ValidationIssue(
                "risk_rating",
                "warning",
                "High risk rating requires human approval.",
            )
        )

    return issues


def score_confidence(fields: ExtractedFields, issues: list[ValidationIssue], context_scores: list[float]) -> float:
    data = fields.as_dict()
    present_ratio = sum(1 for value in data.values() if value is not None and value != "" and value != []) / len(data)
    issue_penalty = min(len(issues) * 0.12, 0.45)
    retrieval_boost = min(max(context_scores or [0.0]) * 0.20, 0.20)
    return round(max(0.0, min(1.0, present_ratio - issue_penalty + retrieval_boost)), 3)


def route_decision(confidence: float, issues: list[ValidationIssue]) -> ReviewDecision:
    has_error = any(issue.severity == "error" for issue in issues)
    has_warning = any(issue.severity == "warning" for issue in issues)
    if has_error:
        return ReviewDecision.REJECTED
    if has_warning or confidence < 0.82:
        return ReviewDecision.NEEDS_REVIEW
    return ReviewDecision.APPROVED
