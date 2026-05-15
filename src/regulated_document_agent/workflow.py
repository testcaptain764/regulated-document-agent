# Code produced by Thomas Serdioukov.

from __future__ import annotations

import time
from collections.abc import Callable

from .extraction import extract_structured_fields
from .models import DocumentInput, WorkflowState
from .providers import ExtractionProvider
from .retrieval import InMemoryVectorStore
from .storage import SQLiteWorkflowStore
from .text_processing import chunk_text, extract_text
from .validation import route_decision, score_confidence, validate_fields


Node = Callable[[WorkflowState], WorkflowState]


class RegulatedDocumentWorkflow:
    """Small LangGraph-style node runner with explicit state transitions."""

    def __init__(
        self,
        store: SQLiteWorkflowStore | None = None,
        max_retries: int = 2,
        extraction_provider: ExtractionProvider | None = None,
    ) -> None:
        self.store = store
        self.max_retries = max_retries
        self.extraction_provider = extraction_provider
        self.nodes: list[tuple[str, Node]] = [
            ("extract_text", self._extract_text),
            ("chunk_and_embed", self._chunk_and_embed),
            ("retrieve_context", self._retrieve_context),
            ("structured_extraction", self._structured_extraction),
            ("validate", self._validate),
            ("score_and_route", self._score_and_route),
            ("write_back", self._write_back),
        ]

    def run(self, document: DocumentInput) -> WorkflowState:
        state = WorkflowState(document=document)
        state.add_event("document_received", {"filename": document.filename})
        for node_name, node in self.nodes:
            state = self._run_node_with_retry(node_name, node, state)
        return state

    def _run_node_with_retry(self, node_name: str, node: Node, state: WorkflowState) -> WorkflowState:
        for attempt in range(1, self.max_retries + 2):
            try:
                start = time.perf_counter()
                state.add_event("node_started", {"node": node_name, "attempt": attempt})
                state = node(state)
                elapsed_ms = round((time.perf_counter() - start) * 1000, 3)
                state.add_event("node_completed", {"node": node_name, "attempt": attempt, "elapsed_ms": elapsed_ms})
                return state
            except Exception as exc:
                state.add_event("node_failed", {"node": node_name, "attempt": attempt, "error": type(exc).__name__})
                if getattr(exc, "retryable", True) is False:
                    raise
                if attempt > self.max_retries:
                    raise
        return state

    def _extract_text(self, state: WorkflowState) -> WorkflowState:
        state.raw_text = extract_text(state.document)
        state.add_event("text_extracted", {"characters": len(state.raw_text)})
        return state

    def _chunk_and_embed(self, state: WorkflowState) -> WorkflowState:
        state.chunks = chunk_text(state.raw_text)
        state.add_event("chunks_created", {"count": len(state.chunks)})
        return state

    def _retrieve_context(self, state: WorkflowState) -> WorkflowState:
        store = InMemoryVectorStore()
        store.add_chunks(state.chunks)
        query = "applicant amount jurisdiction effective expiry risk obligations validation"
        state.retrieved_context = store.search(query)
        state.add_event(
            "context_retrieved",
            {"chunks": [chunk.chunk_id for chunk in state.retrieved_context]},
        )
        return state

    def _structured_extraction(self, state: WorkflowState) -> WorkflowState:
        if self.extraction_provider:
            state.extracted = self.extraction_provider.extract(state.raw_text)
            details = state.extracted.as_dict() | {"provider": self.extraction_provider.name}
        else:
            state.extracted = extract_structured_fields(state.raw_text)
            details = state.extracted.as_dict() | {"provider": "local-regex"}
        state.add_event("fields_extracted", details)
        return state

    def _validate(self, state: WorkflowState) -> WorkflowState:
        state.validation_issues = validate_fields(state.extracted)
        state.add_event("rules_validated", {"issues": len(state.validation_issues)})
        return state

    def _score_and_route(self, state: WorkflowState) -> WorkflowState:
        state.confidence = score_confidence(
            state.extracted,
            state.validation_issues,
            [chunk.score for chunk in state.retrieved_context],
        )
        state.decision = route_decision(state.confidence, state.validation_issues)
        state.add_event("decision_routed", {"decision": state.decision.value, "confidence": state.confidence})
        return state

    def _write_back(self, state: WorkflowState) -> WorkflowState:
        if self.store:
            self.store.save_workflow(state)
            state.add_event("workflow_persisted", {"store": str(self.store.db_path)})
        return state
