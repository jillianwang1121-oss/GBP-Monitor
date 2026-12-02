# Architecture / 架构说明

```mermaid
flowchart TB
  B[Local browser / 本地浏览器] --> UI[Streamlit web service]
  UI --> AUTH[Password gate]
  AUTH --> WS[Seven workspaces / 七个工作台]
  WS --> DB[(SQLite + shared snapshot)]
  SCH[Python scheduler] --> ALLOW[Fail-closed source allow-list]
  ALLOW --> COL[Source-specific collectors]
  COL --> DQ[Normalisation, retry, quality checks]
  DQ --> DB
  ENV[Local .env] --> AUTH
  ENV --> ALLOW
```

## Runtime boundaries

- `web`: reads shared local state and renders the bilingual interface.
- `collector`: runs scheduled Python collection independently of page views.
- `gbp_data`: Docker volume for SQLite, snapshots, cache, and runtime backups.
- `.env`: local-only secrets and the explicit source allow-list; never commit it.

This repository is scoped to local Docker use. It contains no public hosting, TLS, domain, cloud-storage, email, SMS, LLM, RAG, or autonomous-agent integration.
