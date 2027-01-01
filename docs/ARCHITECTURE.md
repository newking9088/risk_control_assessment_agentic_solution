# Architecture

A multi-tenant web application that guides analysts through a fraud risk assessment and uses LLMs to draft the work. The architecture is built around three ideas:

1. **Tenant isolation in the database**, not just in application code (Postgres Row-Level Security).
2. **Deterministic scoring around LLM labels**, so every rating is reproducible (see [AI Design](AI_DESIGN.md)).
3. **Human review at every step**; the model proposes and the analyst decides.

## System overview

![Logical architecture](diagrams/svg/02a_plan_a_logical.svg)

| Component | Technology | Port |
|-----------|-----------|------|
| Frontend SPA | React 18, Vite, TanStack Router and Query | 3000 |
| Backend API | FastAPI (Python 3.13), psycopg3 | 8000 |
| Auth service | Express + Better Auth | 3001 |
| Database | PostgreSQL 16 (pgvector image) | 5432 |
| Cache | Redis 7 | 6379 |
| LLM | Any OpenAI-compatible endpoint | external |

### Request flow

```
Browser → nginx (prod) → /api/*  → FastAPI backend
                       → /auth/* → Auth service
```

Every backend request is authenticated by calling the auth service's session endpoint. Results are cached in-process for 60 seconds (SHA-256-keyed LRU, 2,048 entries) behind a circuit breaker (5 failures opens it for 30 seconds). Roles are enforced per router: `viewer`, `analyst`, `delivery_lead`, `admin`. See [ADR 001](ADR/001-session-auth-over-jwt.md).

## Multi-tenancy

All application tables carry `tenant_id`. The backend opens every query through `get_tenant_cursor()`, which switches to the role `rca_app`, sets `app.current_tenant_id` for the transaction, and Postgres RLS policies filter rows by it. A bug in a route cannot leak another tenant's data because the database refuses to return it. Integration tests run against a real Postgres to prove the isolation. See [ADR 002](ADR/002-postgres-rls-with-app-current-tenant.md).

![Multi-tenant request sequence](diagrams/svg/02f_multitenant_seq.svg)

## AI pipeline

![AI pipeline](diagrams/svg/02g_ai_pipeline.svg)

1. A document is uploaded and validated (MIME type **and** magic bytes, 50 MB cap), stored in blob storage (local, Azure Blob, or S3), and its text extracted (pdfplumber, PyMuPDF, python-docx, openpyxl).
2. Text is split with a sliding-window chunker (1,500 characters, 200 overlap) and stored in `app.document_chunks`.
3. **Step 1** selects chunks by category and runs three extractors in parallel to build a persisted unit snapshot.
4. **Steps 2 to 5** call the LLM for labels and judgments; **code** computes ratings with lookup matrices. **Step 6** is a pure matrix lookup.
5. The analyst can edit and approve results throughout; changes are written to an audit trail.

Retrieval is category-based chunk selection, not vector search. The `embedding` column and pgvector image are in place for a future semantic retrieval step (see [ADR 005](ADR/005-chunk-selection-before-vector-retrieval.md) and `diagrams/future/`). The full design rationale, guardrails, and limitations are in [AI_DESIGN.md](AI_DESIGN.md).

## Data model

![Core ER diagram](diagrams/svg/02d_er_core.svg)

| Area | Tables |
|------|--------|
| Tenancy and users | `tenants`, `users`, `role_configs`, `assessment_collaborators`, `presence`, `notifications` |
| Assessment core | `assessments`, `assessment_risks`, `assessment_controls`, `qa_profiles`, `ao_snapshots` |
| Documents | `assessment_documents`, `document_chunks` |
| Reference data | `taxonomy_schemas`, `control_catalog` |
| Workflow and audit | `approval_requests`, `approvals`, `audit_events`, `audit_logs`, `wip_sessions` |
| Chat | `chat_messages`, `chat_telemetry` |
| Auth (Better Auth) | `auth.account`, `auth.session`, `auth.verification` |

Schema files live in `db_provisioning/db/init/` with sequential prefixes and are applied on first container start. Every `app.*` table has an RLS policy.

## Security

![Trust zones](diagrams/svg/02j_trust_zones.svg)

- httpOnly session cookies, no tokens in JavaScript.
- RLS on every tenant table; per-request tenant context.
- Uploads validated by MIME type and magic bytes; user HTML sanitized.
- LLM inputs stripped of markup; secrets are never logged.
- Global per-IP rate limit.

Vulnerability reporting: see [SECURITY.md](../SECURITY.md).

## Deployment

The application ships as three container images (backend, frontend, auth service) built by GitHub Actions and pushed to GHCR. Kubernetes manifests live in a separate GitOps repository that CI updates with the new image tags. For local development, `docker-compose.yml` runs Postgres and Redis, and `docker-compose.local.yml` runs the whole stack.

![CI/CD pipeline](diagrams/svg/05b_cicd_pipeline.svg)

Additional diagrams (Azure and Kubernetes variants, sequence flows, wizard state) are in [`docs/diagrams/`](diagrams/), with D2 sources next to the rendered SVGs. Regenerate with `bash docs/scripts/render_d2.sh --svg`.
