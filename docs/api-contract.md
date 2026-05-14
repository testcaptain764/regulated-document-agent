# API Contract

## `GET /health`

Returns service status.

```json
{
  "status": "ok"
}
```

## `POST /documents/process`

Accepts a multipart document upload.

Request:

```bash
curl -F "file=@data-samples/sample-permit-application.txt" http://localhost:8000/documents/process
```

Response:

```json
{
  "document_id": "uuid",
  "decision": "approved",
  "confidence": 0.9,
  "extracted_fields": {
    "document_type": "Environmental Permit Application",
    "applicant_name": "Northern Grid Services Inc.",
    "effective_date": "2026-06-01",
    "expiry_date": "2027-06-01",
    "requested_amount": 185000.0,
    "jurisdiction": "Alberta",
    "risk_rating": "Medium",
    "obligations": ["Maintain inspection records for seven years."]
  },
  "validation_issues": [],
  "retrieved_context": []
}
```

## `POST /documents/process-sample`

Processes the bundled sample document.

## `POST /documents/process-high-risk-sample`

Processes the bundled high-risk sample and routes it to human review.

## `GET /reviews`

Lists documents routed to human review.

## `PATCH /reviews/{review_id}`

Approves or rejects a pending review item.

Request:

```json
{
  "status": "approved",
  "reviewer": "Thomas Serdioukov",
  "notes": "Reviewed supporting evidence."
}
```

Response:

```json
{
  "review_id": 1,
  "document_id": "uuid",
  "status": "approved",
  "reason": "High risk rating requires human approval.",
  "reviewer": "Thomas Serdioukov",
  "resolution_notes": "Reviewed supporting evidence.",
  "reviewed_at": "2026-05-14 15:20:43",
  "created_at": "2026-05-14T15:20:03.807988+00:00"
}
```

## `GET /metrics`

Returns decision counts, average confidence, pending review count, audit event count, and active prompt versions.
