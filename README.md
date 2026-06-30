# Enterprise AI Agent for Regulated Document Processing

A portfolio-grade reference implementation for accountable AI document processing: extraction, validation, confidence routing, human review, and audit logging.

The MVP runs locally without an API key. It uses deterministic local retrieval and rule-based extraction so the workflow is easy to test, then leaves clear extension points for OpenAI or Azure OpenAI, PostgreSQL, and pgvector.

![CivicFlow AI document workflow interface](docs/screenshots/main-workspace.png)

## Why This Matters

Production AI workflows need validation, routing, review, observability, and audit trails, not just prompts. This project demonstrates those controls in a compact FastAPI application that is easy to run locally and reason about in code review.

CivicFlow is a fictional demo brand used for synthetic workflow examples.

## What It Does

1. Accepts a document upload.
2. Extracts text.
3. Chunks the document.
4. Retrieves relevant context.
5. Extracts structured fields.
6. Validates fields against business rules.
7. Scores confidence.
8. Routes to `approved`, `needs_review`, or `rejected`.
9. Writes results to SQLite.
10. Records audit events.

## Architecture At A Glance

```mermaid
flowchart LR
    A["Document upload"] --> B["Text extraction"]
    B --> C["Chunking"]
    C --> D["RAG-style retrieval"]
    D --> E["Structured extraction"]
    E --> F["Rule validation"]
    F --> G["Confidence scoring"]
    G --> H{"Route"}
    H -->|approved| I["Write-back"]
    H -->|needs review| J["Human review queue"]
    H -->|rejected| I
    I --> K["Audit log"]
    J --> K
```

## Project Layout

- `src/regulated_document_agent/`: application code
- `tests/`: workflow tests
- `data-samples/`: sample regulated documents
- `docs/architecture.md`: system architecture and upgrade path
- `docs/api-contract.md`: endpoint examples
- `docs/security-review.md`: security findings and fixes
- `docs/evaluation-report.md`: local workflow evaluation summary
- `docs/cost-latency-metrics.md`: cost and latency model
- `docs/failure-modes.md`: failure modes and handling plan
- `infra/docker/`: local container runtime
- `infra/sql/`: PostgreSQL-oriented schema sketch
- `.github/workflows/`: CI, Docker build, and dependency review workflows

## Screenshots

Main workspace:

![Main workspace](docs/screenshots/main-workspace.png)

Human review queue:

![Human review queue](docs/screenshots/review-queue.png)

## Run Locally

Windows PowerShell:

```powershell
python -m venv .venv
.\.venv\Scripts\Activate.ps1
pip install -r requirements.txt
$env:PYTHONPATH = "src"
uvicorn regulated_document_agent.main:app --reload
```

macOS/Linux:

```bash
python -m venv .venv
source .venv/bin/activate
pip install -r requirements.txt
export PYTHONPATH=src
uvicorn regulated_document_agent.main:app --reload
```

Then open:

- `http://localhost:8000/main`
- `http://localhost:8000/docs`
- `http://localhost:8000/health`

## Run With A Real OpenAI Extractor

The default extractor is local and deterministic. To test with a live model, create a private `.env` file from the example file and switch the provider:

```powershell
Copy-Item .env.example .env
```

Set these values in `.env`:

```text
AGENT_PROVIDER=openai
OPENAI_API_KEY=your-new-api-key
OPENAI_EXTRACTION_MODEL=gpt-4o-mini
```

Restart the server after changing `.env`. Confirm the active provider without exposing the key:

```bash
curl http://localhost:8000/agent/status
```

Then process a document through the same upload endpoint or the web UI. Keep `.env` private; it is intentionally ignored by git.

Process the bundled sample:

```bash
curl -X POST http://localhost:8000/documents/process-sample
```

Process a high-risk sample that routes to review:

```bash
curl -X POST http://localhost:8000/documents/process-high-risk-sample
```

Read operational metrics:

```bash
curl http://localhost:8000/metrics
```

Read agent provider status:

```bash
curl http://localhost:8000/agent/status
```

Upload a document:

```bash
curl -F "file=@data-samples/sample-permit-application.txt" http://localhost:8000/documents/process
```

## Run Tests

Windows PowerShell:

```powershell
$env:PYTHONPATH = "src"
python -m unittest discover -s tests
```

macOS/Linux:

```bash
PYTHONPATH=src python -m unittest discover -s tests
```

`pytest` also works if it is installed.

## Sample Data

All files in `data-samples/` are synthetic examples created for local testing and portfolio demonstration. They do not contain real personal, client, or government program data.

Included samples:

- `sample-permit-application.txt`: approved permit-style document.
- `high-risk-review-required.txt`: high-risk document routed to human review.
- `claim-funding-request.txt`: claim funding request suitable for upload testing.

## Publishing

This folder can be published as its own standalone repository. See `docs/publishing.md` for a short release checklist, repository description, and suggested GitHub topics.

The included `LICENSE` uses Apache License 2.0.

Runtime artifacts are intentionally ignored by git. Do not publish `data/workflow.db` or local virtual environments.
