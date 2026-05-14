# Security Review

This document records the security hardening applied for the local application.

## Fixed Issues

### Unbounded upload size

The document upload endpoint previously read the full uploaded file into memory. A large file could exhaust memory or degrade the service.

Fix:

- Added `MAX_UPLOAD_BYTES`, defaulting to 2 MB.
- Rejects oversized files with HTTP `413`.
- Rejects empty uploads with HTTP `400`.

### Unsupported file types

The upload endpoint previously accepted arbitrary filenames and content types.

Fix:

- Allows only `.txt` and `.pdf` extensions.
- Allows only `text/plain`, `application/pdf`, and `application/octet-stream` content types.
- Normalizes uploaded filenames to their basename before storing metadata.

### Browser-side HTML injection

The web UI previously rendered API-returned document fields and retrieved chunks with `innerHTML`. If uploaded document content contained HTML-like payloads, a browser could interpret it as markup.

Fix:

- Replaced dynamic `innerHTML` rendering with DOM node creation and `textContent`.
- Removed unsafe insertion patterns from `static/app.js`.

### Missing security headers

The application previously returned pages without common browser hardening headers.

Fix:

- Added `X-Content-Type-Options: nosniff`.
- Added `X-Frame-Options: DENY`.
- Added `Referrer-Policy: same-origin`.
- Added a strict Content Security Policy for the application page.
- Added a documentation-specific CSP so FastAPI Swagger assets still load.

### Unbounded review queue response

The review queue endpoint previously returned all queued reviews.

Fix:

- Capped review queue responses to a safe default.
- Store-level `list_reviews` now clamps the limit between 1 and 100.

## Remaining Production Considerations

- Add authentication and authorization before exposing reviewer or document endpoints beyond a local demo.
- Add per-client rate limiting for upload and sample-processing endpoints.
- Store uploads outside process memory for larger production files.
- Replace the PDF placeholder with a dedicated parser and content scanning pipeline.
- Add audit retention policies and database backup controls.

