# Regulated Document Agent Test Cases

This checklist covers the prototype's core operations for local and OpenAI-backed validation.

| ID | Area | Case | Expected result |
| --- | --- | --- | --- |
| TC-01 | Startup | Open `/health`. | Returns `{"status":"ok"}`. |
| TC-02 | Startup | Open `/agent/status`. | Returns provider, model, and key-configured flag without exposing a secret. |
| TC-03 | Web UI | Open `/main`. | Main workspace renders with upload, sample, review queue, and monitoring sections. |
| TC-04 | Sample workflow | Click `Run permit sample`. | Workflow returns `approved`, populated fields, retrieved chunks, and no validation errors. |
| TC-05 | Review workflow | Click `Run review sample`. | Workflow returns `needs_review` and creates a pending review item. |
| TC-06 | Upload workflow | Upload `data-samples/claim-funding-request.txt`. | Workflow extracts claim fields and returns a routed decision. |
| TC-07 | Upload validation | Upload an unsupported extension. | API returns `400` with an unsupported-file message. |
| TC-08 | Upload validation | Upload an empty text file. | API returns `400` with an empty-document message. |
| TC-09 | Upload validation | Upload a file larger than `MAX_UPLOAD_BYTES`. | API returns `413`. |
| TC-10 | Review queue | Click `Refresh queue`. | Button returns to `Refresh queue`, status line reports refreshed item count, and latest reviews render. |
| TC-11 | Review queue | Request `/reviews?limit=1`. | API returns at most one review. |
| TC-12 | Review queue | Request `/reviews?limit=1000`. | API rejects the request with `422`. |
| TC-13 | Review action | Approve or reject a pending review. | Review status updates, queue refreshes, and metrics refresh. |
| TC-14 | Monitoring | Click `Refresh metrics`. | Metrics render provider status, pending reviews, audit events, decisions, and prompt version. |
| TC-15 | Security headers | Open `/main`. | Response includes `X-Content-Type-Options`, `X-Frame-Options`, and a restrictive CSP. |
| TC-16 | Provider failure | Use an invalid key, exhausted quota, or invalid model. | API returns `502` with a non-secret provider error message. |

Last validated locally with unit tests, live HTTP checks, and browser interaction against `http://127.0.0.1:8000/main`.
