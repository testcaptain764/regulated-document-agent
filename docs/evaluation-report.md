# Evaluation Report

## Scope

This evaluation covers the deterministic local workflow used in the repository. The current application does not require an external model provider, so the report focuses on extraction correctness, validation routing, and review behavior for bundled sample documents.

## Test Cases

| Case | Expected Decision | Key Fields |
| --- | --- | --- |
| Permit application | `approved` | Applicant, dates, amount, jurisdiction, risk rating |
| High-risk funding request | `needs_review` | Amount over threshold and high risk warning |
| Missing-field document | `rejected` | Missing date, jurisdiction, and risk fields |
| Claim funding request | `approved` | Program claim request under automatic threshold |

## Current Results

- Workflow unit tests: 8 passing.
- Decision routing: all bundled decision scenarios route as expected.
- Upload validation: unsupported extensions, empty uploads, and oversized uploads are rejected.
- Browser rendering: returned document content is inserted with `textContent`, not raw HTML.

## Recommended Next Evaluation Layer

- Add a JSONL fixture with expected fields for 20 to 50 representative documents.
- Track field-level precision and recall by field name.
- Add adversarial documents containing malformed dates, duplicate fields, conflicting amounts, and HTML-like payloads.
- Compare local extraction against OpenAI or Azure OpenAI structured-output extraction once a provider is enabled.

