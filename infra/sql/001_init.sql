CREATE TABLE IF NOT EXISTS processed_documents (
    document_id TEXT PRIMARY KEY,
    filename TEXT NOT NULL,
    decision TEXT NOT NULL,
    confidence REAL NOT NULL,
    extracted_fields JSONB NOT NULL,
    validation_issues JSONB NOT NULL,
    created_at TIMESTAMPTZ NOT NULL DEFAULT now()
);

CREATE TABLE IF NOT EXISTS human_review_queue (
    review_id BIGSERIAL PRIMARY KEY,
    document_id TEXT NOT NULL REFERENCES processed_documents(document_id),
    status TEXT NOT NULL DEFAULT 'pending',
    reason TEXT NOT NULL,
    assigned_to TEXT,
    reviewer TEXT,
    resolution_notes TEXT,
    reviewed_at TIMESTAMPTZ,
    created_at TIMESTAMPTZ NOT NULL DEFAULT now()
);

CREATE TABLE IF NOT EXISTS audit_log (
    audit_id BIGSERIAL PRIMARY KEY,
    document_id TEXT NOT NULL,
    event_type TEXT NOT NULL,
    details JSONB NOT NULL DEFAULT '{}'::jsonb,
    occurred_at TIMESTAMPTZ NOT NULL DEFAULT now()
);

CREATE TABLE IF NOT EXISTS prompt_versions (
    prompt_key TEXT PRIMARY KEY,
    version TEXT NOT NULL,
    content TEXT NOT NULL,
    status TEXT NOT NULL,
    created_at TIMESTAMPTZ NOT NULL DEFAULT now()
);
