# Failure Modes

## Upload Failure

Cause:

- Unsupported file extension.
- Unsupported content type.
- Empty file.
- File exceeds `MAX_UPLOAD_BYTES`.

Handling:

- Return `400` for unsupported or empty uploads.
- Return `413` for oversized uploads.
- Do not persist rejected uploads.

## Extraction Failure

Cause:

- Missing required fields.
- Malformed or ambiguous document text.
- PDF parser placeholder cannot read a real binary PDF.

Handling:

- Route incomplete documents to `rejected`.
- Record validation issues.
- Keep raw document parsing isolated from write-back logic.

## Retrieval Failure

Cause:

- Empty document.
- Poor token overlap with the retrieval query.

Handling:

- Continue extraction from raw text.
- Return empty or low-score retrieved chunks.
- Include retrieval scores in API output.

## Workflow Node Failure

Cause:

- Unexpected parser, validation, or persistence exception.

Handling:

- Each workflow node is retried.
- Audit events record node start, completion, failure, attempt number, and elapsed time.

## Human Review Failure

Cause:

- Review item does not exist.
- Unsupported review status.

Handling:

- Return `404` for missing review items.
- Return `400` for invalid status.
- Persist approved/rejected review decisions with reviewer metadata and audit events.

## Production Gaps

- Add authenticated reviewer sessions.
- Add rate limiting.
- Add durable object storage for uploaded files.
- Add real PDF parsing and malware scanning before extracting content.
- Add database migrations instead of inline schema upgrade logic.

