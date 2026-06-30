# Codex Context: Regulated Document Agent

## Purpose

This repository is a local-first prototype for regulated document workflow automation. It models an enterprise document-processing agent with upload validation, text extraction, chunking, RAG-style retrieval, structured field extraction, validation rules, confidence scoring, routing, persistence, human review, metrics, and audit logging.

The default runtime is deterministic and does not require an API key. Optional OpenAI extraction is wired through environment configuration, but the MVP remains testable offline once dependencies are installed.

## Repository Location

- Local path: `C:\Users\tomsl\Documents\Codex\regulated-document-agent`
- GitHub remote: `https://github.com/tserd-io/regulated-document-agent.git`
- Default branch: `main`

## Runtime Shape

The FastAPI app is exposed from `regulated_document_agent.main:app`, which imports `app` from `src/regulated_document_agent/api.py`.

Primary endpoints:

- `GET /main`: static operational UI.
- `GET /health`: health check.
- `GET /agent/status`: provider status without secrets.
- `POST /documents/process`: multipart upload for `.txt` and `.pdf`.
- `POST /documents/process-sample`: bundled approved sample.
- `POST /documents/process-high-risk-sample`: bundled review-routed sample.
- `GET /reviews`: paginated human-review queue.
- `PATCH /reviews/{review_id}`: resolve pending review item.
- `GET /metrics`: decisions, average confidence, pending reviews, audit count, prompt versions.

## Core Workflow

`RegulatedDocumentWorkflow` in `src/regulated_document_agent/workflow.py` runs these nodes:

1. `extract_text`
2. `chunk_and_embed`
3. `retrieve_context`
4. `structured_extraction`
5. `validate`
6. `score_and_route`
7. `write_back`

Each node records audit events for start/completion/failure and uses retry handling. `ProviderError` is marked non-retryable.

## Important Modules

- `api.py`: FastAPI app, upload validation, security headers, review and metrics endpoints.
- `workflow.py`: LangGraph-style sequential node runner with explicit state.
- `models.py`: dataclasses for input, chunks, extracted fields, validation issues, workflow state, and decisions.
- `text_processing.py`: UTF-8 text extraction, PDF placeholder path, word chunking.
- `retrieval.py`: local bag-of-words embeddings and cosine similarity over in-memory chunks.
- `extraction.py`: deterministic regex extraction for fields and obligations.
- `validation.py`: required-field checks, supported jurisdictions, amount/risk warnings, confidence scoring, routing.
- `storage.py`: SQLite schema and persistence for processed documents, review queue, audit log, and prompt versions.
- `providers.py`: local/default behavior plus OpenAI extraction provider. Azure OpenAI currently appears as configuration scaffolding, not an active extraction implementation.
- `settings.py`: minimal `.env` loader that does not override existing environment variables.
- `evaluation.py`: deterministic helper for evaluating expected decisions and fields.

## Data And Persistence

Default database path is `data/workflow.db`, controlled by `WORKFLOW_DB_PATH`.

SQLite tables:

- `processed_documents`
- `human_review_queue`
- `audit_log`
- `prompt_versions`

Runtime artifacts are ignored by git. Keep `.env`, local DBs, virtual environments, and smoke logs unpublished.

## Validation And Routing Rules

Required fields:

- `document_type`
- `applicant_name`
- `effective_date`
- `expiry_date`
- `requested_amount`
- `jurisdiction`
- `risk_rating`

Supported jurisdictions:

- Alberta
- British Columbia
- Ontario
- Saskatchewan

Rules:

- Missing required fields are `error`s.
- Unsupported jurisdiction is an `error`.
- `requested_amount > 250000` is a `warning`.
- `expiry_date <= effective_date` is an `error`.
- `risk_rating == high` is a `warning`.

Routing:

- Any `error` -> `rejected`.
- Any `warning` or confidence `< 0.82` -> `needs_review`.
- Otherwise -> `approved`.

Confidence is based on present field ratio, issue penalty, and retrieval score boost.

## Local Setup

This machine did not have `python` on PATH during the first test run. Use either an activated project venv or Codex's bundled Python.

Project venv created during smoke testing:

```powershell
cd "C:\Users\tomsl\Documents\Codex\regulated-document-agent"
.\.venv\Scripts\Activate.ps1
```

Install dependencies:

```powershell
.\.venv\Scripts\python.exe -m pip install -r requirements.txt
```

Run tests:

```powershell
$env:PYTHONPATH = "src"
.\.venv\Scripts\python.exe -m unittest discover -s tests
```

Run server:

```powershell
$env:PYTHONPATH = "src"
$env:AGENT_PROVIDER = "local"
.\.venv\Scripts\python.exe -m uvicorn regulated_document_agent.main:app --host 127.0.0.1 --port 8000
```

Open:

- `http://127.0.0.1:8000/main`
- `http://127.0.0.1:8000/docs`
- `http://127.0.0.1:8000/health`

## Test Run Results

Test command:

```powershell
$env:PYTHONPATH = "src"
.\.venv\Scripts\python.exe -m unittest discover -s tests
```

Result:

- `Ran 20 tests`
- `OK`
- Warning observed: `StarletteDeprecationWarning` from `fastapi.testclient`, saying Starlette's TestClient use of `httpx` is deprecated and to install `httpx2`.

Live smoke command used port `8010` with `AGENT_PROVIDER=local` and `WORKFLOW_DB_PATH=data/smoke-workflow.db`.

Smoke results:

```json
{
  "health": "ok",
  "provider": "local",
  "api_key_configured": false,
  "sample_decision": "approved",
  "sample_confidence": 1.0,
  "high_risk_decision": "needs_review",
  "high_risk_confidence": 0.818,
  "reviews_total": 1,
  "pending_reviews": 1,
  "audit_events": 40
}
```

The smoke server was stopped after the run.

## Provider Notes

Default provider:

- `AGENT_PROVIDER=local` or unset means regex extraction via `extraction.py`.

OpenAI extraction:

- Set `AGENT_PROVIDER=openai`.
- Set `OPENAI_API_KEY`.
- Optional: `OPENAI_EXTRACTION_MODEL`, default `gpt-4o-mini`.
- `/agent/status` reports whether an API key is configured but does not expose the key.

Potential implementation concern:

- `providers.py` calls `client.responses.parse(..., text_format=ExtractionResult)`. Verify compatibility against the installed OpenAI Python SDK before relying on the live OpenAI path.

## Known Gaps And Cautions

- PDF support is currently a placeholder that decodes bytes and prepends a placeholder message. Add real PDF parsing before real PDF use.
- Reviewer authentication and role-based access are not implemented.
- No rate limiting or malware scanning.
- SQLite inline schema evolution is used instead of migrations.
- Local retrieval is bag-of-words only.
- The backlog says "real embeddings and pgvector storage" are complete, but the current code still uses local in-memory retrieval and only includes pgvector SQL sketches under `infra/sql`.
- Azure OpenAI is represented by config dataclasses but is not wired into `build_extraction_provider_from_env`.

## Useful Future Tasks

- Add real PDF extraction using `pypdf` or `pdfplumber`.
- Add authenticated reviewer sessions.
- Add database migrations and a test database fixture that isolates API tests per test case.
- Decide whether to keep regex extraction as the deterministic baseline while adding schema-constrained OpenAI extraction tests behind an environment flag.
- Update TestClient dependency path or pin compatible FastAPI/Starlette/httpx versions to remove the deprecation warning.
- Reconcile docs/backlog claims about pgvector and real embeddings with the actual implementation.
