# Fraud Risk and Control Assessment

[![CI](https://github.com/newking9088/risk_control_assessment_agentic_solution/actions/workflows/ci.yml/badge.svg)](https://github.com/newking9088/risk_control_assessment_agentic_solution/actions/workflows/ci.yml)
[![Security scans](https://github.com/newking9088/risk_control_assessment_agentic_solution/actions/workflows/scan.yml/badge.svg)](https://github.com/newking9088/risk_control_assessment_agentic_solution/actions/workflows/scan.yml)
[![License: MIT](https://img.shields.io/badge/License-MIT-blue.svg)](LICENSE)

Turn a description of a business process into a rated list of its fraud risks. A language model reads the document and drafts each answer, code computes every rating, and an analyst reviews each step.

The finished assessment downloads as a [PDF report](docs/reports/online-checkout-and-refunds.pdf).

![The summary of a finished assessment: overall ratings, counts, and charts of the risks before and after controls.](docs/images/step-7.png)

## Run it

You need [Docker](https://docs.docker.com/get-started/get-docker/) and [uv](https://docs.astral.sh/uv/getting-started/installation/).

```bash
git clone https://github.com/newking9088/risk_control_assessment_agentic_solution.git
cd risk_control_assessment_agentic_solution
uv run demo.py
```

The first start takes a few minutes, because it builds the images. It then goes through a whole assessment of a made-up online shop, and prints its address and a sign-in.

The demo needs no key. Fixed rules in [`demo/model.py`](demo/model.py) answer in place of a language model, and the page says so. Everything else is the real application.

| Command | What it does |
|---|---|
| `uv run demo.py --live` | Uses a real model, with `OPENAI_API_KEY` from your environment. Each assessment costs money |
| `uv run demo.py --check` | Fails unless every step gave a result. CI runs this |
| `uv run demo.py --stop` | Stops, and keeps the data |
| `uv run demo.py --reset` | Stops, and deletes the data |

If port 3000 is taken, set `RCA_PORT` to another one. To change the code, see [Contributing](CONTRIBUTING.md#set-up).

The demo has one account for each role. They work only on your computer:

| Email | Password | Can |
|---|---|---|
| `viewer@example.com` | `Viewer1234!` | Read |
| `analyst@example.com` | `Analyst1234!` | Create and change assessments |
| `lead@example.com` | `Lead1234!` | Also change settings and taxonomies |
| `admin@example.com` | `Admin@1234` | Also manage users and read the audit log |

## The problem

A fraud risk assessment asks a business unit which fraud risks it has, how bad they could be, and how well its controls hold up. By hand, that means reading process documents, answering a long questionnaire, and writing a reason for every rating. The result depends on who does it.

This platform writes the first draft and keeps the method the same each time. Every answer stays open to review, so a risk owner or an auditor can challenge it.

It works for any industry. The risks, controls, and questions are data files, with made-up samples for [banking, e-commerce, and insurance](docs/samples).

## Seven steps

![Seven steps. The model reads and labels in steps 1 to 5, code computes every rating, and an analyst reviews every step.](docs/diagrams/assessment-steps.svg)

The [user guide](docs/USER_GUIDE.md) shows each step, and the [demo script](docs/DEMO.md) walks an audience through them.

## How the AI is used

These are fixed steps with single model calls, not an autonomous agent. People sign assessments and auditors challenge them, so the same inputs must give the same rating.

- **The model labels, and code rates.** The model picks from fixed lists, such as `Low` to `Very High`. Lookup tables turn the labels into ratings. ([decision 003](docs/ADR/003-deterministic-scoring-around-llm-labels.md))
- **Doubt counts as risk.** A question that the document does not answer is saved as yes and marked for a person to check. A false no hides a risk, and a false yes costs one check.
- **Disagreement goes to a person.** If the model says that a risk does not apply but two or more answers point to it, the risk is flagged. ([decision 004](docs/ADR/004-human-in-the-loop-review-flag.md))
- **Only needed questions are asked.** 31 questions come first. A yes decides which of the other 65 to ask.

[AI design](docs/AI_DESIGN.md) has the details and the limits.

## Architecture

![The browser talks to nginx, which routes calls to the sign-in service and the backend. The backend uses PostgreSQL, Redis, and a language model.](docs/diagrams/architecture.svg)

| Part | Technology |
|---|---|
| Pages | React 18, TanStack Router and Query, Recharts |
| Backend | FastAPI, Python 3.13 |
| Sign-in | Better Auth, with sessions in cookies |
| Data | PostgreSQL 16 with row-level security, Redis 7 |
| Model | Any service with an OpenAI-compatible API |

PostgreSQL itself keeps the data of each tenant apart, so a mistake in a route can't show one tenant's data to another. ([decision 002](docs/ADR/002-postgres-rls-with-app-current-tenant.md)) See [Architecture](docs/ARCHITECTURE.md) and all [decision records](docs/ADR/README.md).

## Where things live

The platform is split into three repositories, so that a change to the application, to the cloud services, or to a deployment is reviewed on its own.

| Repository | Holds | Change it to |
|---|---|---|
| This repository | The pages, the backend, the sign-in service, the database schema, the demo, and the tests. A release publishes three container images | Add a feature or fix a fault |
| [Infrastructure](https://github.com/newking9088/risk_control_assessment_agentic_solution_iac) | Terraform for the Azure services: network, Key Vault, PostgreSQL, Redis, storage, and others, for four environments | Add or resize a cloud service |
| [GitOps](https://github.com/newking9088/risk_control_assessment_agentic_solution_gitops) | A Helm chart, and one short file for each environment with its version, address, and size. Argo CD deploys what is merged there | Deploy or roll back a version |

Only this repository is needed to run the demo. To see the same application on Kubernetes, run the demo in the GitOps repository: it starts a small cluster in Docker, and Argo CD deploys the published images to it.

Nothing runs in the cloud. The Azure settings are placeholders, and the infrastructure does not create the cluster that a real deployment needs.

## Limits

- Nobody has measured how good the model's suggestions are ([#26](../../issues/26)). The tests cover the rules around the model, not its judgment.
- Text inside an uploaded document could try to steer the model. The fixed lists limit the damage, and the review by a person is the main defense.
- The model does not pick controls. A person links them in step 5 ([#50](../../issues/50)).
- Sign-in accounts come from a script, not from the admin page ([#51](../../issues/51)), and sign-ins are not in the audit log ([#52](../../issues/52)).
- Uploaded files go to a folder, which suits one server ([#53](../../issues/53)).
- It has run on one computer, and never in production.

The [project board](https://github.com/users/newking9088/projects/5) shows what comes next.

## More

[User guide](docs/USER_GUIDE.md) · [Architecture](docs/ARCHITECTURE.md) · [AI design](docs/AI_DESIGN.md) · [Decisions](docs/ADR/README.md) · [API](docs/API.md) · [Runbook](docs/RUNBOOK.md) · [Contributing](CONTRIBUTING.md) · [How I run this repository](docs/how-i-work.md) · [Security](SECURITY.md) · [Changelog](CHANGELOG.md)

## License

[MIT](LICENSE)
