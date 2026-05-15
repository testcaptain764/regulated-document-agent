# Code produced by Thomas Serdioukov.

from __future__ import annotations

import os
from dataclasses import asdict
from pathlib import Path
from typing import Any

from fastapi import FastAPI, File, HTTPException, Query, Request, UploadFile
from pydantic import BaseModel, Field
from fastapi.responses import FileResponse, RedirectResponse
from fastapi.staticfiles import StaticFiles

from .models import DocumentInput
from .providers import ProviderError, build_extraction_provider_from_env, provider_status
from .settings import load_dotenv
from .storage import SQLiteWorkflowStore
from .workflow import RegulatedDocumentWorkflow

load_dotenv()

DB_PATH = Path(os.getenv("WORKFLOW_DB_PATH", "data/workflow.db"))
PACKAGE_DIR = Path(__file__).resolve().parent
STATIC_DIR = PACKAGE_DIR / "static"
MAX_UPLOAD_BYTES = int(os.getenv("MAX_UPLOAD_BYTES", str(2 * 1024 * 1024)))
ALLOWED_CONTENT_TYPES = {"text/plain", "application/pdf", "application/octet-stream"}
ALLOWED_EXTENSIONS = {".txt", ".pdf"}

app = FastAPI(
    title="Enterprise AI Agent for Regulated Document Processing",
    version="0.1.0",
)
app.mount("/static", StaticFiles(directory=STATIC_DIR), name="static")

store = SQLiteWorkflowStore(DB_PATH)
workflow = RegulatedDocumentWorkflow(store=store, extraction_provider=build_extraction_provider_from_env())


class ReviewUpdateRequest(BaseModel):
    status: str = Field(pattern="^(approved|rejected)$")
    reviewer: str = Field(min_length=1, max_length=80)
    notes: str = Field(default="", max_length=500)


@app.middleware("http")
async def add_security_headers(request: Request, call_next):
    response = await call_next(request)
    response.headers["X-Content-Type-Options"] = "nosniff"
    response.headers["X-Frame-Options"] = "DENY"
    response.headers["Referrer-Policy"] = "same-origin"
    if request.url.path == "/main" or request.url.path.startswith("/static/"):
        response.headers["Cache-Control"] = "no-store"
    if request.url.path in {"/docs", "/redoc"}:
        response.headers["Content-Security-Policy"] = (
            "default-src 'self' https://cdn.jsdelivr.net; "
            "img-src 'self' data: https://fastapi.tiangolo.com; "
            "style-src 'self' 'unsafe-inline' https://cdn.jsdelivr.net; "
            "script-src 'self' 'unsafe-inline' https://cdn.jsdelivr.net"
        )
    else:
        response.headers["Content-Security-Policy"] = (
            "default-src 'self'; img-src 'self' data:; style-src 'self'; script-src 'self'"
        )
    return response


@app.get("/", include_in_schema=False)
def root() -> RedirectResponse:
    return RedirectResponse(url="/main")


@app.get("/main", include_in_schema=False)
def main_page() -> FileResponse:
    return FileResponse(STATIC_DIR / "main.html")


@app.get("/health")
def health() -> dict[str, str]:
    return {"status": "ok"}


@app.get("/agent/status")
def agent_status() -> dict[str, Any]:
    return provider_status()


@app.post("/documents/process")
async def process_document(file: UploadFile = File(...)) -> dict[str, Any]:
    content = await _read_validated_upload(file)
    try:
        state = workflow.run(
            DocumentInput(
                filename=_safe_filename(file.filename),
                content=content,
                content_type=file.content_type or "application/octet-stream",
            )
        )
    except ProviderError as exc:
        raise HTTPException(status_code=502, detail=str(exc)) from exc
    return {
        "document_id": state.document_id,
        "decision": state.decision.value,
        "confidence": state.confidence,
        "extracted_fields": state.extracted.as_dict(),
        "validation_issues": [asdict(issue) for issue in state.validation_issues],
        "retrieved_context": [
            {"chunk_id": chunk.chunk_id, "score": chunk.score, "text": chunk.text}
            for chunk in state.retrieved_context
        ],
    }


@app.get("/reviews")
def list_reviews(
    limit: int = Query(default=10, ge=1, le=100),
    offset: int = Query(default=0, ge=0),
) -> dict[str, Any]:
    return store.list_reviews(limit=limit, offset=offset)


@app.patch("/reviews/{review_id}")
def update_review(review_id: int, payload: ReviewUpdateRequest) -> dict[str, Any]:
    try:
        return store.update_review(review_id, payload.status, payload.reviewer, payload.notes)
    except KeyError as exc:
        raise HTTPException(status_code=404, detail=str(exc)) from exc
    except ValueError as exc:
        raise HTTPException(status_code=400, detail=str(exc)) from exc


@app.get("/metrics")
def metrics() -> dict[str, Any]:
    return store.metrics()


@app.post("/documents/process-sample")
def process_sample() -> dict[str, Any]:
    sample_path = Path(__file__).parents[2] / "data-samples" / "sample-permit-application.txt"
    return _process_sample_path(sample_path)


@app.post("/documents/process-high-risk-sample")
def process_high_risk_sample() -> dict[str, Any]:
    sample_path = Path(__file__).parents[2] / "data-samples" / "high-risk-review-required.txt"
    return _process_sample_path(sample_path)


def _process_sample_path(sample_path: Path) -> dict[str, Any]:
    content = sample_path.read_bytes()
    try:
        state = workflow.run(
            DocumentInput(
                filename=sample_path.name,
                content=content,
                content_type="text/plain",
            )
        )
    except ProviderError as exc:
        raise HTTPException(status_code=502, detail=str(exc)) from exc
    return {
        "document_id": state.document_id,
        "decision": state.decision.value,
        "confidence": state.confidence,
        "extracted_fields": state.extracted.as_dict(),
        "validation_issues": [asdict(issue) for issue in state.validation_issues],
        "retrieved_context": [
            {"chunk_id": chunk.chunk_id, "score": chunk.score, "text": chunk.text}
            for chunk in state.retrieved_context
        ],
    }


def _safe_filename(filename: str | None) -> str:
    if not filename:
        return "uploaded-document"
    safe_name = Path(filename).name.replace("\x00", "")
    return safe_name or "uploaded-document"


async def _read_validated_upload(file: UploadFile) -> bytes:
    filename = _safe_filename(file.filename)
    suffix = Path(filename).suffix.lower()
    content_type = file.content_type or "application/octet-stream"

    if suffix not in ALLOWED_EXTENSIONS:
        raise HTTPException(status_code=400, detail="Only .txt and .pdf files are supported.")

    if content_type not in ALLOWED_CONTENT_TYPES:
        raise HTTPException(status_code=400, detail="Unsupported upload content type.")

    content = await file.read(MAX_UPLOAD_BYTES + 1)
    if len(content) > MAX_UPLOAD_BYTES:
        raise HTTPException(status_code=413, detail="Uploaded document exceeds the maximum supported size.")

    if not content.strip():
        raise HTTPException(status_code=400, detail="Uploaded document is empty.")

    return content
