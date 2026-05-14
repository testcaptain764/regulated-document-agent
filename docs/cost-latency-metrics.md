# Cost And Latency Metrics

## Local MVP Runtime

The default runtime uses local deterministic extraction and bag-of-words retrieval. It has no external model cost.

| Operation | Cost | Expected Local Latency |
| --- | ---: | ---: |
| Text upload validation | $0 | milliseconds |
| Text extraction | $0 | milliseconds |
| Chunking and local retrieval | $0 | milliseconds for sample documents |
| Rule validation | $0 | milliseconds |
| SQLite write-back | $0 | milliseconds |

## Production Model Cost Model

When OpenAI or Azure OpenAI providers are enabled, track:

- input tokens per document
- output tokens per extraction
- embedding tokens per chunk
- model cost per document
- p50, p95, and p99 latency by workflow node
- retry count by node
- human review rate

## Metrics Available In The App

The `/metrics` endpoint currently exposes:

- decision counts
- average confidence by decision
- pending review count
- audit event count
- active prompt versions

The `/main` page includes a monitoring panel that reads this endpoint.

