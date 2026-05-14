# Architecture

## Purpose

This lab demonstrates an enterprise AI agent for regulated document processing. The prototype keeps the system runnable locally while modeling production patterns: stateful orchestration, retrieval-augmented extraction, rule validation, human review, write-back, and audit logging.

## Runtime Flow

```mermaid
flowchart LR
    A["Document upload"] --> B["Text extraction"]
    B --> C["Chunking"]
    C --> D["Local embedding index"]
    D --> E["RAG retrieval"]
    E --> F["Structured extraction"]
    F --> G["Rule validation"]
    G --> H["Confidence scoring"]
    H --> I{"Route"}
    I -->|approved| J["Document write-back"]
    I -->|needs_review| K["Human review queue"]
    I -->|rejected| J
    J --> L["Audit log"]
    K --> L
```

## Components

- `api.py`: FastAPI upload and review endpoints.
- `workflow.py`: LangGraph-style node runner with explicit shared state.
- `text_processing.py`: text extraction and chunking.
- `retrieval.py`: deterministic in-memory vector retrieval for local MVP use.
- `extraction.py`: structured field extraction from retrieved context.
- `validation.py`: business rule checks, confidence scoring, and conditional routing.
- `storage.py`: SQLite persistence for processed documents, review queue, and audit events.
- `providers.py`: provider configuration contracts for local, OpenAI, and Azure OpenAI paths.
- `evaluation.py`: deterministic evaluation helper for expected decisions and fields.

## Production Upgrade Path

- Replace local bag-of-words embeddings with OpenAI or Azure OpenAI embeddings.
- Replace regex extraction with schema-constrained model output.
- Replace SQLite with PostgreSQL and pgvector.
- Add LangGraph directly once the workflow needs persisted graph state, retries, and resumability.
- Add reviewer authentication and role-based access before handling real regulated data.

## Production Signals Included

- Retry event logging for workflow nodes.
- Prompt version table seeded with the active extraction prompt.
- Review queue approval/rejection endpoint.
- Monitoring endpoint and dashboard panel.
- pgvector schema sketch for future embedding storage.
