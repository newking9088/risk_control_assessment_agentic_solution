# API

All paths start with `/api/v1`, except `/api/health`. A browser signs in at `/api/auth/sign-in/email`, and the session cookie goes with each later request.

Every field of every request is in the interactive reference at `/api/docs`, which is on unless `ENABLE_DOCS=false`. This page lists what exists and who may use it.

Roles, from least to most: `viewer`, `analyst`, `delivery_lead`, `admin`. Each includes the ones before it. A user without a tenant is refused.

## Assessments

| Method | Path | Role | What it does |
|---|---|---|---|
| GET | `/assessments` | viewer | List. `?shared_with_me=true` limits it to those shared with you |
| POST | `/assessments` | analyst | Create |
| GET | `/assessments/{id}` | viewer | Read |
| PATCH | `/assessments/{id}` | analyst | Change details, answers, step, or status |
| DELETE | `/assessments/{id}` | analyst | Archive |
| POST | `/upload?assessment_id={id}` | analyst | Upload a document, up to 50 MB |
| GET | `/assessments/{id}/documents` | viewer | List documents |
| GET | `/assessments/{id}/documents/{doc_id}/file` | viewer | Download a document |
| DELETE | `/assessments/{id}/documents/{doc_id}` | analyst | Delete a document and its text |
| GET | `/assessments/{id}/summary` | viewer | Step 7: overall ratings, what decides them, and each risk with its controls |
| GET | `/assessments/{id}/report.pdf` | viewer | Step 7: the summary as a PDF report |

## Steps that use the model

These can take minutes. They share a lower request limit.

| Method | Path | Role | What it does |
|---|---|---|---|
| POST | `/assessments/{id}/ao-overview` | analyst | Step 1: summarize the document into a snapshot |
| GET | `/assessments/{id}/ao-snapshot` | analyst | Read the snapshot |
| PUT | `/assessments/{id}/ao-profile` | analyst | Correct the profile in the snapshot |
| POST | `/assessments/{id}/qa-run` | analyst | Step 2: answer the questionnaire |
| GET | `/assessments/{id}/qa-answers` | analyst | Read answers and evidence |
| PUT | `/assessments/{id}/qa-answers` | analyst | Correct one answer |
| POST | `/agent/risk-applicability` | analyst | Step 3: decide which risks apply |
| POST | `/agent/inherent-risk-ratings` | analyst | Step 4: label each risk, then rate it in code |
| POST | `/agent/controls-effectiveness` | analyst | Step 5: rate each control |
| POST | `/agent/residual-risk-ratings` | analyst | Step 6: look up the rating after controls. No model |
| POST | `/chat` | viewer | Ask a question. The answer arrives as `chat:token` events, then `chat:done` or `chat:error` |
| GET | `/chat/{session_id}/history` | viewer | Read a chat |

Each `/agent` call takes `{ "assessment_id": "<uuid>" }`.

## Risks and controls of an assessment

| Method | Path | Role | What it does |
|---|---|---|---|
| GET, POST | `/assessments/{id}/risks` | analyst | List or add |
| POST | `/assessments/{id}/risks/import-from-taxonomy` | analyst | Add the risks of the chosen taxonomy |
| PATCH, DELETE | `/assessments/{id}/risks/{risk_id}` | analyst | Change or remove. A changed score gives a new rating |
| GET, POST | `/assessments/{id}/controls` | analyst | List or add |
| PATCH, DELETE | `/assessments/{id}/controls/{control_id}` | analyst | Change or remove |

## Shared lists

| Method | Path | Role | What it does |
|---|---|---|---|
| GET | `/taxonomy`, `/taxonomy/{id}`, `/taxonomy/{id}/export` | viewer | List, read, or export |
| POST | `/taxonomy`, `/taxonomy/{id}/upload` | analyst | Create one, then fill it from a spreadsheet |
| PATCH | `/taxonomy/{id}/items` | analyst | Edit its risks or controls |
| PATCH, DELETE | `/taxonomy/{id}` | delivery_lead | Change or delete |
| GET | `/controls`, `/controls/{id}`, `/controls/sources`, `/controls/report` | viewer | List, read, or export as CSV |
| POST | `/controls`, `/controls/upload` | analyst | Add one, or many from a spreadsheet |
| DELETE | `/controls/{id}` | analyst | Delete |

## Working together

| Method | Path | Role | What it does |
|---|---|---|---|
| GET | `/assessments/{id}/collaborators` | viewer | List |
| POST | `/assessments/{id}/collaborators` | analyst | Add |
| PATCH, DELETE | `/assessments/{id}/collaborators/{collab_id}` | analyst | Change or remove |
| GET, POST | `/assessments/{id}/presence` | viewer | See who is there, or say that you are |
| GET | `/assessments/{id}/events` | viewer | Changes by others, as they happen |
| GET | `/notifications`, `/notifications/stream` | viewer | List, or receive as they happen |
| PATCH | `/notifications/{id}/read`, `/notifications/read-all` | viewer | Mark as read |
| POST | `/approvals`, `/approvals/{id}/approve` | analyst | Ask for approval of a risk, or give it |

## Administration

| Method | Path | Role | What it does |
|---|---|---|---|
| GET | `/settings` | viewer | Read |
| POST | `/settings`, `/settings/clear-cache`, `/settings/reset`, `/settings/reset-defaults` | delivery_lead | Change or reset |
| GET, POST | `/admin/users` | admin | List or add |
| PATCH, DELETE | `/admin/users/{id}` | admin | Change or remove |
| GET, PUT, POST | `/admin/roles`, `/admin/roles/{role}`, `/admin/roles/reset` | admin | Read, change, or reset what each role may do |
| GET | `/admin/audit-logs`, `/admin/audit-logs/insights`, `/admin/audit-logs/export` | admin | Read, count, or export the audit log |
| GET, POST, PATCH | `/admin/approvals`, `/admin/approvals/{id}` | admin | List, add, or decide |

`/admin/taxonomy` is an older copy of `/taxonomy`.

## Errors

```json
{ "error": { "code": "ASSESSMENT_NOT_FOUND", "message": "assessment not found" } }
```

Some older routes answer `{ "detail": "..." }` instead.

| Status | Meaning |
|---|---|
| 401 | Not signed in |
| 403 | The role is too low, or the user has no tenant |
| 404 | Not found, or it belongs to another tenant |
| 422 | A field is wrong, or an earlier step is missing |
| 429 | Too many requests |
| 503 | The model gave no answers |
