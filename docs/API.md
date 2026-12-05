# API Reference

All endpoints are prefixed `/api/v1/`. Authentication is via session cookie set by the auth service (`/api/auth`).

**Roles** (least → most privileged): `viewer` → `analyst` → `delivery_lead` → `admin`. Minimum roles below are enforced per router in `backend/app/main.py`; some endpoints add a stricter gate.

---

## Health

| Method | Path | Auth |
|--------|------|------|
| GET | `/api/health` | None |

**Response** `200`
```json
{ "status": "ok", "version": "<git-sha>" }
```

---

## Assessments

| Method | Path | Min role | Description |
|--------|------|----------|-------------|
| GET | `/api/v1/assessments` | viewer | List all assessments for the tenant |
| POST | `/api/v1/assessments` | viewer | Create a new assessment |
| GET | `/api/v1/assessments/{id}` | viewer | Get full assessment detail |
| PATCH | `/api/v1/assessments/{id}` | viewer | Update editable fields |
| DELETE | `/api/v1/assessments/{id}` | viewer | Soft-delete (sets status=archived) |

**POST body**
```json
{ "title": "string" }
```

**PATCH body** (all fields optional)
```json
{
  "title": "string",
  "description": "string",
  "scope": "string",
  "assessment_date": "YYYY-MM-DD",
  "owner": "string",
  "business_unit": "string",
  "status": "draft|in_progress|review|complete|archived",
  "current_step": 1,
  "questionnaire": {},
  "questionnaire_notes": {}
}
```

**GET response** (single)
```json
{
  "id": "uuid",
  "title": "string",
  "description": "string|null",
  "scope": "string|null",
  "assessment_date": "YYYY-MM-DD|null",
  "owner": "string|null",
  "business_unit": "string|null",
  "status": "draft",
  "current_step": 1,
  "questionnaire": {},
  "questionnaire_notes": {},
  "created_by": "uuid",
  "tenant_id": "uuid",
  "created_at": "ISO8601",
  "updated_at": "ISO8601"
}
```

---

## Risks

| Method | Path | Min role | Description |
|--------|------|----------|-------------|
| GET | `/api/v1/assessments/{id}/risks` | viewer | List risks for an assessment |
| POST | `/api/v1/assessments/{id}/risks` | analyst | Add a risk |
| PATCH | `/api/v1/assessments/{id}/risks/{risk_id}` | analyst | Update risk fields |
| DELETE | `/api/v1/assessments/{id}/risks/{risk_id}` | analyst | Remove a risk |

**POST body**
```json
{
  "name": "string",
  "category": "string",
  "source": "EXT|INT",
  "description": "string (optional)"
}
```

**PATCH body** (all optional)
```json
{
  "name": "string",
  "category": "string",
  "source": "EXT|INT",
  "applicable": true,
  "inherent_likelihood": "low|medium|high|critical",
  "inherent_impact": "low|medium|high|critical",
  "residual_likelihood": "low|medium|high|critical",
  "residual_impact": "low|medium|high|critical",
  "rationale": "string"
}
```

---

## Controls

| Method | Path | Min role | Description |
|--------|------|----------|-------------|
| GET | `/api/v1/assessments/{id}/controls` | viewer | List controls |
| POST | `/api/v1/assessments/{id}/controls` | analyst | Add a control |
| PATCH | `/api/v1/assessments/{id}/controls/{control_id}` | analyst | Update control |
| DELETE | `/api/v1/assessments/{id}/controls/{control_id}` | analyst | Remove a control |

**POST body**
```json
{
  "risk_id": "uuid (optional)",
  "name": "string",
  "type": "Preventive|Detective|Corrective|Directive (optional)",
  "is_key": false,
  "description": "string (optional)"
}
```

**PATCH body** (all optional)
```json
{
  "name": "string",
  "control_ref": "string",
  "type": "Preventive|Detective|Corrective|Directive",
  "is_key": true,
  "description": "string",
  "design_effectiveness": 1,
  "operating_effectiveness": 4,
  "overall_effectiveness": "Effective|Partially Effective|Needs Improvement|Ineffective|Not Tested",
  "rationale": "string",
  "evidence_ref": "string"
}
```

---

## Documents

| Method | Path | Min role | Description |
|--------|------|----------|-------------|
| POST | `/api/v1/assessments/{id}/documents` | analyst | Upload a document (`multipart/form-data`) |
| GET | `/api/v1/assessments/{id}/documents` | viewer | List uploaded documents |
| DELETE | `/api/v1/assessments/{id}/documents/{doc_id}` | analyst | Delete document |

---

## Chat

| Method | Path | Min role | Description |
|--------|------|----------|-------------|
| POST | `/api/v1/chat` | viewer | Send message; returns SSE stream |
| GET | `/api/v1/chat/{session_id}/history` | viewer | Get chat history |

SSE event types: `chat:token`, `chat:done`, `chat:error`.

---

## Approvals

| Method | Path | Min role | Description |
|--------|------|----------|-------------|
| POST | `/api/v1/assessments/{id}/approvals` | analyst | Submit for approval |
| GET | `/api/v1/assessments/{id}/approvals` | viewer | List approval records |
| PATCH | `/api/v1/assessments/{id}/approvals/{approval_id}` | delivery_lead | Approve or reject |

---

## Admin

| Method | Path | Min role | Description |
|--------|------|----------|-------------|
| GET | `/api/v1/admin/users` | delivery_lead | List users |
| POST | `/api/v1/admin/taxonomy` | delivery_lead | Create taxonomy schema |
| GET | `/api/v1/admin/taxonomy` | delivery_lead | List taxonomy schemas |

---

## Assessment preparation (Step 1)

| Method | Path | Min role | Description |
|--------|------|----------|-------------|
| POST | `/api/v1/assessments/{id}/ao-overview` | analyst | Build the unit snapshot (overview, fraud surface, profile) from the uploaded document |
| GET | `/api/v1/assessments/{id}/ao-snapshot` | analyst | Read the persisted snapshot |
| PUT | `/api/v1/assessments/{id}/ao-profile` | analyst | Save analyst edits to the profile |

## Questionnaire (Step 2)

| Method | Path | Min role | Description |
|--------|------|----------|-------------|
| POST | `/api/v1/assessments/{id}/qa-run` | analyst | Run the two-pass AI questionnaire |
| GET | `/api/v1/assessments/{id}/qa-answers` | analyst | Read answers and evidence |
| PUT | `/api/v1/assessments/{id}/qa-answers` | analyst | Save analyst edits |

## Agent (LLM-driven steps)

Each endpoint takes `{ "assessment_id": "<uuid>" }` and runs synchronously.

| Method | Path | Min role | Description |
|--------|------|----------|-------------|
| POST | `/api/v1/agent/risk-applicability` | analyst | Applicability, evidence, risk statement, confidence, `requires_review` |
| POST | `/api/v1/agent/inherent-risk-ratings` | analyst | LLM labels, then code computes inherent ratings |
| POST | `/api/v1/agent/controls-effectiveness` | analyst | Score each control; aggregate per risk |
| POST | `/api/v1/agent/residual-risk-ratings` | analyst | Matrix lookup (no LLM) |

If the LLM is unavailable, the endpoints fall back to conservative defaults; see [AI Design](AI_DESIGN.md).

## Reference data

| Method | Path | Min role | Description |
|--------|------|----------|-------------|
| GET | `/api/v1/taxonomy` | viewer | List taxonomies |
| POST | `/api/v1/taxonomy` | analyst | Create a taxonomy |
| GET | `/api/v1/taxonomy/{id}` | viewer | Read a taxonomy |
| PATCH | `/api/v1/taxonomy/{id}` | delivery_lead | Update a taxonomy |
| DELETE | `/api/v1/taxonomy/{id}` | delivery_lead | Delete a taxonomy |
| POST | `/api/v1/taxonomy/{id}/upload` | analyst | Upload a taxonomy spreadsheet |
| PATCH | `/api/v1/taxonomy/{id}/items` | analyst | Edit taxonomy items |
| GET | `/api/v1/taxonomy/{id}/export` | viewer | Export a taxonomy |

The controls library is served under `/api/v1/controls` (`backend/app/routes/controls_catalog.py`).

## Collaboration and notifications

| Method | Path | Min role | Description |
|--------|------|----------|-------------|
| GET, POST | `/api/v1/assessments/{id}/collaborators` | viewer | List or add collaborators |
| PATCH, DELETE | `/api/v1/assessments/{id}/collaborators/{collab_id}` | viewer | Change role or remove (further gated in the handler) |
| GET, POST | `/api/v1/assessments/{id}/presence` | viewer | Who is viewing |
| GET | `/api/v1/assessments/{id}/events` | viewer | Live assessment events (SSE) |
| GET | `/api/v1/notifications` | viewer | List notifications |
| PATCH | `/api/v1/notifications/{id}/read` | viewer | Mark one read |
| PATCH | `/api/v1/notifications/read-all` | viewer | Mark all read |
| GET | `/api/v1/notifications/stream` | viewer | Notification stream (SSE) |

The interactive, always-current reference is the Swagger UI at `/api/docs` when `ENABLE_DOCS=true`.

---

## Error format

```json
{ "error": { "code": "NOT_FOUND", "message": "Assessment not found" } }
```

HTTP status codes: `400` validation, `401` unauthenticated, `403` insufficient role, `404` not found, `422` schema error, `500` server error.
