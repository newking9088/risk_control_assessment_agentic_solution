# Architecture

A multi-tenant web application that guides analysts through a fraud risk assessment and uses LLMs to draft the work. Three ideas shape it:

1. **Tenant isolation in the database**, not just in application code (Postgres Row-Level Security).
2. **Deterministic scoring around LLM labels**, so every rating is reproducible (see [AI Design](AI_DESIGN.md)).
3. **Human review at every step**; the model proposes and the analyst decides.

## System overview

![The browser talks to nginx, which routes calls to the sign-in service and the backend. The backend uses PostgreSQL, Redis, and a language model.](diagrams/architecture.svg)

| Component | Technology | Port |
|-----------|-----------|------|
| Pages | React 18, Vite, TanStack Router and Query, served by nginx | 3000 |
| Backend API | FastAPI (Python 3.13), psycopg3 | 8000 |
| Auth service | Express + Better Auth | 3001 |
| Database | PostgreSQL 16 (pgvector image) | 5432 |
| Cache | Redis 7 | 6379 |
| LLM | Any OpenAI-compatible endpoint | external |

### Request flow

```
Browser → nginx (prod) → /api/*  → FastAPI backend
                       → /api/auth/* → Auth service
```

Every backend request is authenticated by calling the auth service's session endpoint. Results are cached in-process for 60 seconds (SHA-256-keyed LRU, 2,048 entries) behind a circuit breaker (5 failures opens it for 30 seconds). Roles are enforced per router: `viewer`, `analyst`, `delivery_lead`, `admin`. See [ADR 001](ADR/001-session-auth-over-jwt.md).

## Multi-tenancy

All application tables carry `tenant_id`. The backend opens every query through `get_tenant_cursor()`, which switches to the role `rca_app`, sets `app.current_tenant_id` for the transaction, and Postgres RLS policies filter rows by it. A bug in a route cannot leak another tenant's data because the database refuses to return it. Integration tests run against a real Postgres to prove the isolation. See [ADR 002](ADR/002-postgres-rls-with-app-current-tenant.md).

![The backend takes the tenant from the session, switches to a limited role, and sets the tenant before each query.](diagrams/tenant-isolation.svg)

## AI pipeline

![Seven steps. The model reads and labels in steps 1 to 5, code computes every rating, and an analyst reviews every step.](diagrams/assessment-steps.svg)

1. A document is uploaded and validated (MIME type **and** magic bytes, 50 MB cap), and its text extracted (pdfplumber, PyMuPDF, python-docx, openpyxl).
2. Text is split with a sliding-window chunker (1,500 characters, 200 overlap) and stored in `app.document_chunks`.
3. **Step 1** selects chunks by category and runs three extractors in parallel to build a persisted unit snapshot.
4. **Steps 2 to 5** call the LLM for labels and judgments; **code** computes ratings with lookup matrices. **Step 6** is a pure matrix lookup.
5. The analyst can change every result. Each change is written to the audit log.

Retrieval is category-based chunk selection, not vector search. The `embedding` column and pgvector image are in place for a future semantic retrieval step (see [ADR 005](ADR/005-chunk-selection-before-vector-retrieval.md) for when that would be worth it). The full design rationale, guardrails, and limitations are in [AI_DESIGN.md](AI_DESIGN.md).

## Data model

![A tenant owns assessments, a taxonomy, and a control catalog. An assessment has a snapshot, documents, risks, and questionnaire answers.](diagrams/data-model.svg)

| Area | Tables |
|------|--------|
| Tenancy and users | `tenants`, `users`, `role_configs`, `assessment_collaborators`, `presence`, `notifications` |
| Assessment core | `assessments`, `assessment_risks`, `assessment_controls`, `qa_profiles`, `ao_snapshots` |
| Documents | `assessment_documents`, `document_chunks` |
| Reference data | `taxonomy_schemas`, `control_catalog` |
| Workflow and audit | `approval_requests`, `approvals`, `audit_events`, `audit_logs`, `wip_sessions` |
| Chat | `chat_messages`, `chat_telemetry` |
| Auth (Better Auth) | `auth.account`, `auth.session`, `auth.verification` |

The SQL files are in `db_provisioning/db/init/`. They run in order when the database is first created. Every `app.*` table has an RLS policy.

## Security

- httpOnly session cookies, no tokens in JavaScript.
- RLS on every tenant table; per-request tenant context.
- Accounts, roles, and tenants are set by an administrator. Nobody can sign up, and a user without a tenant is refused.
- Viewers can only read. Changing settings needs the `delivery_lead` role.
- Uploads are checked by type and by their first bytes.
- `app/audit.py` writes one row to `app.audit_logs` for each change that a signed-in person makes. The application can add rows but not change or delete them.
- LLM inputs stripped of markup; secrets are never logged.
- A request limit for each address, and a lower one for each session on the steps that call the model. Each worker process counts on its own.

Vulnerability reporting: see [SECURITY.md](../SECURITY.md).

## Deployment

The application is three container images: backend, frontend, and sign-in service. Each merge to `main` publishes them to the GitHub container registry, tagged with the commit. Each [release](releasing.md) publishes them with its version. Kubernetes manifests live in a separate GitOps repository, which gets the new tags where one is set up.

On one computer, `docker-compose.demo.yml` runs everything, and `docker-compose.yml` runs only PostgreSQL and Redis for development.

![A pull request runs CI, and a merge publishes three images. A GitOps repository and Argo CD deploy them where those are set up.](diagrams/delivery.svg)

## Request flows

### Uploading a document

![The backend checks the file, records it, splits its text into parts, and saves them.](diagrams/upload.svg)

The file goes to the folder in `LOCAL_BLOB_PATH`, and can be downloaded again.

### Deciding whether a risk applies

![For each risk, the model decides and gives evidence. Code flags a no that the questionnaire contradicts.](diagrams/risk-decision.svg)

### Answering a chat question

![The backend passes the model's answer to the browser as it arrives, then saves both messages.](diagrams/chat.svg)

## Changing a diagram

Edit `docs/scripts/draw_diagrams.py` and run `python docs/scripts/draw_diagrams.py`. It needs no packages, and stops if a label does not fit its box. CI fails if the drawings and the script differ.
