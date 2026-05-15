# Regulated Document Agent Test Plan

This test plan covers the prototype's local workflow, OpenAI-backed extraction path, web interface, review queue, monitoring view, and public-release hygiene.

## Automated Test Matrix

| ID | Area | Test | Expected result |
| --- | --- | --- | --- |
| AT-01 | Startup | `GET /health` | Returns `{"status":"ok"}`. |
| AT-02 | Routing | `GET /` without following redirects | Returns `307` with `Location: /main`. |
| AT-03 | Web UI | `GET /main` | Returns `200`, restrictive security headers, and `Cache-Control: no-store`. |
| AT-04 | API docs | `GET /docs` | Returns `200` with Swagger-compatible CSP allowances. |
| AT-05 | Agent status | `GET /agent/status` | Returns provider metadata and key-configured boolean without returning the key. |
| AT-06 | Upload validation | Upload `.html` content | Returns `400`; unsupported extension is rejected. |
| AT-07 | Upload validation | Upload empty `.txt` content | Returns `400`; empty document is rejected. |
| AT-08 | Upload validation | Upload content larger than `MAX_UPLOAD_BYTES` | Returns `413`; large upload is rejected. |
| AT-09 | Metrics | Process high-risk sample, then `GET /metrics` | Response includes decisions, pending reviews, audit events, and prompt versions. |
| AT-10 | Review action | Process high-risk sample, then approve pending review | Review status, reviewer, and audit trail update. |
| AT-11 | Review pagination | `GET /reviews?limit=1` | Returns a paged object with at most one item, `limit`, `offset`, and `total`. |
| AT-12 | Review pagination | `GET /reviews?limit=1&offset=1` | Returns the requested page offset and a different item when enough data exists. |
| AT-13 | Review pagination | `GET /reviews?limit=1000` | Returns `422`; oversized page requests are rejected. |
| AT-14 | Review validation | Patch review with invalid status | Returns `422`; only `approved` and `rejected` are allowed. |
| AT-15 | Workflow approval | Run complete medium-risk document through workflow | Decision is `approved`; required fields and confidence are populated. |
| AT-16 | Workflow review | Run high-risk funding document through workflow | Decision is `needs_review`; amount and risk warnings are present. |
| AT-17 | Workflow rejection | Run incomplete document through workflow | Decision is `rejected`; required-field errors are present. |
| AT-18 | Retry logic | Inject a temporary node failure | Node is retried and audit records include failure event. |
| AT-19 | Provider injection | Inject fake extraction provider | Workflow uses provider output and records provider name. |
| AT-20 | Provider failure | Inject non-retryable provider error | Error is not retried repeatedly. |
| AT-21 | Settings | Load `.env` test file | Values load without overriding existing environment variables. |

Run:

```powershell
$env:PYTHONPATH = "src"
python -B -m unittest discover -s tests
```

## Manual Browser Test Matrix

| ID | Area | Test | Expected result |
| --- | --- | --- | --- |
| BT-01 | Web UI | Open `/main` | Header, hero, upload form, result panel, review queue, and monitoring dashboard render. |
| BT-02 | Sample workflow | Click `Run permit sample` | Result panel shows `approved`, extracted fields, retrieved chunks, and no issues. |
| BT-03 | Review workflow | Click `Run review sample` | Result panel shows `needs review`; review item appears in queue. |
| BT-04 | Upload workflow | Upload `data-samples/claim-funding-request.txt` | Document processes successfully and shows extracted claim fields. |
| BT-05 | Review queue | Click `Refresh queue` | Button recovers; queue shows exactly the current page of review items. |
| BT-06 | Review queue | Click `Next`, then `Previous` | Queue pages through historical approvals/rejections 10 at a time. |
| BT-07 | Review action | Approve or reject a pending item | Status changes and pending count updates after metrics refresh. |
| BT-08 | Monitoring | Click `Refresh metrics` | Provider, pending reviews, audit event count, decisions, and prompt version render. |
| BT-09 | Cache behavior | Refresh browser after a deploy/restart | Browser loads current JavaScript and CSS without stale behavior. |

## Live Provider Smoke Tests

Use these only when a private `.env` is configured with `AGENT_PROVIDER=openai` and a valid key.

| ID | Area | Test | Expected result |
| --- | --- | --- | --- |
| LT-01 | Provider status | `GET /agent/status` | Shows `provider: openai`, configured model, and `api_key_configured: true`. |
| LT-02 | Live extraction | Upload `data-samples/claim-funding-request.txt` | Returns `200`, extracted claim fields, and a routed decision. |
| LT-03 | Provider failure | Temporarily use invalid model or key | Returns `502` with a non-secret provider error message. |

## Public Release Hygiene

| ID | Area | Test | Expected result |
| --- | --- | --- | --- |
| PT-01 | Secrets | Search tracked files for API-key patterns | No real keys or private `.env` content in tracked files. |
| PT-02 | Git ignore | Check `.gitignore` | `.env`, `.env.*`, `data/`, caches, and virtual environments are ignored. |
| PT-03 | License | Inspect `LICENSE` and `pyproject.toml` | Both identify Apache License 2.0 / `Apache-2.0`. |
| PT-04 | CI | Inspect `.github/workflows` | Unit tests, Docker build, CodeQL, and dependency review workflows exist. |
| PT-05 | Docs | Review README and docs | Public instructions explain local setup, OpenAI setup, samples, publishing, security, and evaluation. |

Last validation should include automated tests, selected live HTTP checks, and browser interaction against `http://127.0.0.1:8000/main`.
