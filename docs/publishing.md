# Publishing Checklist

Use this checklist before moving the lab into its own public repository.

## Repository

- Publish the contents of `regulated-document-agent/` as the repository root.
- Keep `README.md`, `LICENSE`, `pyproject.toml`, `requirements.txt`, `src/`, `tests/`, `docs/`, `data-samples/`, and `infra/`.
- Keep `.github/` if you want standard GitHub Actions for tests, Docker build validation, dependency review, and Dependabot updates.
- Do not publish generated runtime data such as `data/workflow.db`, `.venv/`, `__pycache__/`, or `.pytest_cache/`.
- Keep the included `.gitignore` at the repository root.

## GitHub Security Setup

- Turn on secret scanning and push protection before pushing private configuration history.
- Use the included CI, Docker, and dependency review workflows as the default public checks.
- Add code scanning later only if you want GitHub Advanced Security or CodeQL alerts enabled for this repository.

## Portfolio Notes

- The sample documents are synthetic and contain no real personal, client, or government data.
- The application is a local prototype, not a production system.
- The MVP intentionally defaults to deterministic local retrieval and rule-based extraction so reviewers can run it without an API key.
- OpenAI extraction is available through a private `.env` file, but public clones should still work in local mode without credentials.
- Azure OpenAI, PostgreSQL, and pgvector are documented as upgrade paths rather than required runtime services.

## Suggested Repository Description

Enterprise AI agent prototype for regulated document processing with FastAPI, RAG-style retrieval, structured extraction, validation, human review routing, SQLite write-back, and audit logging.

## Suggested Topics

- ai-agent
- fastapi
- rag
- document-processing
- human-in-the-loop
- audit-logging
- applied-ai
- portfolio-project
