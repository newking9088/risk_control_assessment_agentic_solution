# Fraud Risk & Control Assessment Agentic Solution

[![CI](https://github.com/newking9088/risk_control_assessment_agentic_solution/actions/workflows/ci.yml/badge.svg)](https://github.com/newking9088/risk_control_assessment_agentic_solution/actions/workflows/ci.yml)
[![Security scans](https://github.com/newking9088/risk_control_assessment_agentic_solution/actions/workflows/scan.yml/badge.svg)](https://github.com/newking9088/risk_control_assessment_agentic_solution/actions/workflows/scan.yml)
[![License: MIT](https://img.shields.io/badge/License-MIT-blue.svg)](LICENSE)

An AI-assisted, multi-tenant platform that turns a business-process document into a rated **fraud risk register**: risks identified, inherent risk scored, controls evaluated, and residual risk computed, through a guided 7-step wizard with a human reviewer in control at every step.

It is **industry-neutral**. The risk taxonomy, control library, and question bank are data files, and synthetic sample packs ship for **banking, e-commerce, and insurance**.

> This project is also a worked example of how I design AI systems: LLMs classify and explain, deterministic code decides the numbers, and people approve the result. See [How the AI works](#how-the-ai-works).

---

## The problem

A fraud risk assessment (sometimes called a risk and control self-assessment) asks a business unit: *which fraud risks apply to us, how bad could they be, and how well do our controls hold up?* Done by hand it means reading process documents, answering a long questionnaire, mapping risks to controls, and writing defensible rationales. It takes days per unit, and quality varies by who does it.

This tool does the first draft of that work in minutes and keeps it consistent, while leaving every judgment open to review, so the output is something a risk owner or auditor can actually trust.

**Who it is for:** risk and fraud teams in any organization that sells or services customers, such as banks, insurers, online retailers and marketplaces, and fintechs.

## What you get

- **Upload one document** describing a business unit and get an AI-built profile of its fraud surface.
- **A 96-question diagnostic** answered with cited evidence, using a two-pass design so cost scales with complexity.
- **Applicable risks** selected from your taxonomy, each with a standardized risk statement, evidence, and a confidence score.
- **Inherent, control, and residual ratings** from transparent matrices, not opaque model output.
- **A human-review flag** when the model and the evidence disagree.
- **Multi-tenant isolation** enforced in the database, role-based access, collaboration, and approvals.
- **Bring your own data:** upload your taxonomy and control library as spreadsheets.

## The 7-step wizard

| Step | What happens | AI role |
|---|---|---|
| 1. Preparation | Basic details and the business-process document | Builds the unit snapshot (overview, fraud surface, profile) |
| 2. Questionnaire | 96 diagnostic questions in two passes | Answers with evidence; analyst edits |
| 3. Identify risks | Risks selected from your taxonomy | Applicability, evidence, risk statement, confidence |
| 4. Inherent risk | Likelihood and five impact dimensions | Proposes labels; code computes the rating |
| 5. Evaluate controls | Map and score controls per risk | Scores design and operating effectiveness |
| 6. Risk ratings summary | Residual risk per risk | None, a matrix lookup |
| 7. Assessment summary | Executive report and risk register | None |

A step-by-step walkthrough with sample inputs is in the [User Guide](docs/USER_GUIDE.md).

## Architecture

![The browser talks to nginx, which routes calls to the sign-in service and the backend. The backend uses PostgreSQL, Redis, and a language model.](docs/diagrams/architecture.svg)

| Layer | Technology |
|-------|-----------|
| Frontend | React 18, Vite, TanStack Router and Query, Recharts |
| Backend | FastAPI, Python 3.13, psycopg3 |
| Auth | Better Auth on Express (Node 22), httpOnly session cookies |
| Database | PostgreSQL 16 with Row-Level Security, Redis 7 |
| AI | Any OpenAI-compatible API, provider-agnostic client |

Highlights: **tenant isolation in Postgres RLS** rather than in application code, **session auth** for revocability, and a **GitOps** deployment model. Details are in [Architecture](docs/ARCHITECTURE.md).

## How the AI works

This is a set of **deterministic pipelines with single-shot LLM calls**, not an autonomous agent. That is deliberate: assessments are records people sign and auditors challenge.

![Seven steps. The model reads and labels in steps 1 to 5, code computes every rating, and an analyst reviews every step.](docs/diagrams/assessment-steps.svg)

- **The LLM classifies and explains; code decides the number.** Models choose from closed label sets, labels are validated, and ratings come from lookup matrices, so results are reproducible.
- **Two-pass questionnaire.** A small mandatory profile triggers only the relevant situational questions.
- **Conservative defaults.** A false "No" hides risk and a false "Yes" costs a reviewer a minute, so ambiguity resolves toward surfacing risk.
- **Human-review guardrail.** If the model says "not applicable" while two or more relevant answers say "Yes", the risk is flagged for a person.
- **Industry-adaptable.** Set `ORG_INDUSTRY` to tune vocabulary; swap data files to change taxonomy and controls.

Read the full design, guardrails, and an honest list of known limitations in [docs/AI_DESIGN.md](docs/AI_DESIGN.md), plus the decision records:
[ADR 003 deterministic scoring](docs/ADR/003-deterministic-scoring-around-llm-labels.md) ·
[ADR 004 human-in-the-loop flag](docs/ADR/004-human-in-the-loop-review-flag.md) ·
[ADR 005 chunk selection before vector retrieval](docs/ADR/005-chunk-selection-before-vector-retrieval.md).

---

## Quickstart

### Prerequisites

| Tool | Version | Notes |
|------|---------|-------|
| Docker Desktop | latest | must be running |
| Python | 3.13 | |
| [uv](https://docs.astral.sh/uv/getting-started/installation/) | latest | Python package manager |
| Node.js | 22 | npm 10+ is bundled |
| make | any | on Windows use Git Bash or WSL |

> **Windows:** run the commands below from Git Bash or WSL. `make start` writes logs to `/tmp` and `make stop` uses `pkill`, which need a bash environment.

### 1. Clone

```bash
git clone https://github.com/newking9088/risk_control_assessment_agentic_solution.git
cd risk_control_assessment_agentic_solution
```

### 2. Configure

```bash
cp .env.example .env
cp backend/.env.example backend/.env
cp auth-service/.env.example auth-service/.env
openssl rand -hex 32   # paste into auth-service/.env as BETTER_AUTH_SECRET
```

Defaults work for local development. To enable the AI features, set `OPENAI_API_KEY` in `backend/.env` (and optionally `OPENAI_API_URL`, `OPENAI_MODEL`, and `ORG_INDUSTRY`). Without a key the app still runs, but AI steps return empty results and you complete the assessment manually.

### 3. Install, create the database, start

```bash
make install     # backend (uv), frontend and auth service (npm)
make db-fresh    # start Postgres and Redis, apply all migrations, seed demo users
make start       # auth :3001, backend :8000, frontend :3000
```

Open **http://localhost:3000** and sign in with a demo account (**local development only**):

| Email | Password | Role |
|-------|----------|------|
| `admin@example.com` | `Admin@1234` | admin |
| `analyst@example.com` | `Analyst1234!` | analyst |
| `lead@example.com` | `Lead1234!` | delivery_lead |
| `viewer@example.com` | `Viewer1234!` | viewer |

Override the seeded passwords with `SEED_ADMIN_PASSWORD`, `SEED_ANALYST_PASSWORD`, `SEED_LEAD_PASSWORD`, and `SEED_VIEWER_PASSWORD`.

### 4. Try it with a sample pack

1. On the dashboard, upload a **controls** file, then a **taxonomy** file, from `docs/samples/<industry>/` (`banking`, `ecommerce`, or `insurance`).
2. Create an assessment and, in Step 1, upload that industry's `business_process.docx`.
3. Walk through the wizard. The [User Guide](docs/USER_GUIDE.md) explains each step.

All sample data is synthetic.

### Full stack in containers

`docker compose -f docker-compose.local.yml up --build` runs the backend, frontend, and auth service in containers as well (it needs the same `.env` files).

## Everyday commands

```bash
make start      # start services (starts DB if needed)
make stop       # stop services and containers
make logs       # tail service logs
make test       # backend pytest + frontend vitest
make lint       # ruff + black (backend), eslint (frontend, auth)
make db-fresh   # wipe DB, re-apply all migrations, re-seed
make help       # list all targets
```

Backend integration tests use the real Postgres from `make db-up`; the database is not mocked.

| URL | Description |
|-----|-------------|
| http://localhost:3000 | Frontend app |
| http://localhost:8000/api/docs | FastAPI Swagger UI |
| http://localhost:8000/api/health | Backend health check |

## Repository layout

```
backend/            FastAPI app: routes/, services/ (the AI pipeline), infra/, config/
frontend/           React SPA: routes/, features/wizard/steps/
auth-service/       Better Auth service (Express)
db_provisioning/    SQL migrations (db/init/001 … 017), applied in order
docs/
  AI_DESIGN.md      How the AI works, guardrails, limitations
  ARCHITECTURE.md   System design and diagrams
  USER_GUIDE.md     Wizard walkthrough
  API.md            Endpoint reference
  RUNBOOK.md        Operations
  ADR/              Architecture decision records
  samples/          Synthetic sample packs: banking, ecommerce, insurance
  diagrams/         Diagrams, drawn by scripts/draw_diagrams.py
.github/workflows/  CI (lint, test, build), security scans, image build
```

## Known gaps

- Changes are not written to the audit log yet ([#31](../../issues/31)).
- The text of an uploaded file is kept, but not the file ([#32](../../issues/32)).
- The quality of the model's risk and control suggestions has not been measured ([#26](../../issues/26)).

## Roadmap

- Golden-set evaluation harness for applicability and rating labels, run in CI.
- Prompt registry with versions recorded alongside each result.
- Prompt-injection defenses for uploaded documents and schema-validated model output.
- Semantic retrieval (pgvector) for large or multi-document assessments.
- Per-assessment industry setting, token and cost metering.

## Troubleshooting

**`make db-schema` fails with "could not connect to server".** The container is not healthy yet. Check `docker compose ps` and retry.

**`make db-seed` fails or login says "invalid credentials".** The seed runs the auth service code in-process and needs a reachable database. Run `make db-seed` again once the DB is healthy.

**`make: command not found` on Windows.** Use Git Bash or WSL rather than PowerShell or CMD.

**FastAPI docs return 404.** Set `ENABLE_DOCS=true` in `backend/.env`.

## More documentation

[Architecture](docs/ARCHITECTURE.md) · [AI Design](docs/AI_DESIGN.md) · [User Guide](docs/USER_GUIDE.md) · [API](docs/API.md) · [Runbook](docs/RUNBOOK.md) · [Contributing](CONTRIBUTING.md) · [Security](SECURITY.md) · [Changelog](CHANGELOG.md)

Kubernetes and ArgoCD manifests live in a separate GitOps repository that the CD workflow updates; see [`update-gitops.yaml`](.github/workflows/update-gitops.yaml).

## License

[MIT](LICENSE)
