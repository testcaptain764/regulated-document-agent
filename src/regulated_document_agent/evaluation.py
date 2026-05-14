# Code produced by Thomas Serdioukov.

from __future__ import annotations

from dataclasses import dataclass

from .models import DocumentInput, ReviewDecision
from .workflow import RegulatedDocumentWorkflow


@dataclass(slots=True)
class EvaluationCase:
    name: str
    filename: str
    content: bytes
    expected_decision: ReviewDecision
    expected_fields: dict[str, object]


def evaluate_cases(cases: list[EvaluationCase]) -> dict[str, object]:
    workflow = RegulatedDocumentWorkflow()
    results: list[dict[str, object]] = []
    correct_decisions = 0
    field_matches = 0
    total_fields = 0

    for case in cases:
        state = workflow.run(DocumentInput(filename=case.filename, content=case.content, content_type="text/plain"))
        extracted = state.extracted.as_dict()
        decision_ok = state.decision == case.expected_decision
        correct_decisions += int(decision_ok)

        for field, expected in case.expected_fields.items():
            total_fields += 1
            field_matches += int(extracted.get(field) == expected)

        results.append(
            {
                "name": case.name,
                "decision": state.decision.value,
                "expected_decision": case.expected_decision.value,
                "decision_ok": decision_ok,
                "confidence": state.confidence,
            }
        )

    return {
        "case_count": len(cases),
        "decision_accuracy": round(correct_decisions / len(cases), 3) if cases else 0.0,
        "field_accuracy": round(field_matches / total_fields, 3) if total_fields else 0.0,
        "results": results,
    }

