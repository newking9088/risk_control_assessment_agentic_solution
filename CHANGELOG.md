# Changelog

All notable changes to this project will be documented here.

Format follows [Keep a Changelog](https://keepachangelog.com/en/1.1.0/).

## [Unreleased]

### Changed
- Industry-neutral framing: `ORG_INDUSTRY` setting, neutral question bank, sample packs for banking, e-commerce, and insurance in `docs/samples/`
- Docs now describe the implemented pipeline (no vector retrieval); added `docs/AI_DESIGN.md` and ADRs 003 to 005
- Removed unused dependencies (sentence-transformers, faiss, tiktoken, duckduckgo-search)
- Fixed `respond_json` retry-without-format-hint logic; chat errors no longer leak exception text
- Seed passwords are overridable through environment variables

### Security
- Tenant isolation is now enforced by the database. Before, the application ran as a superuser, which PostgreSQL exempts from row-level security, and 12 tables had no forced policy
- Chat messages belong to a tenant. Messages written before this change can't be read through the application
- Existing databases need `017_tenant_isolation.sql`. Run `make db-schema`

### Changed in the docs
- Eight new diagrams replace 19 that were too small to read or showed things the code does not have
- The README lists known gaps: no audit log entries, and uploaded files are not stored

### Changed in CI
- One CI workflow tests every part and builds all three images on each pull request. It replaces four test workflows and three deploy workflows that only printed a message
- Images are pinned in the GitOps repository only where `GITOPS_REPOSITORY` is set
- Added issue forms, and rewrote the contributing guide to match how work is done

### Fixed
- The settings page saves. It used a table that did not exist
- A database script granted rights to a role that did not exist, which stopped the setup
- The inherent risk step no longer re-renders without end while risks load or when loading fails
- The backend image builds again. It no longer loads an embedding model that nothing uses
- Frontend tests match the current screens

### Added
- Full application scaffold: FastAPI backend, React SPA, Better Auth service
- 7-step assessment wizard (Preparation, Questionnaire, Identify Risks, Inherent Risk, Evaluate Controls, Risk Ratings Summary, Assessment Summary)
- Multi-tenant PostgreSQL with Row-Level Security
- Document ingestion pipeline (extract, chunk, category-based selection)
- SSE streaming chat with LLM
- GitOps repo with ArgoCD ApplicationSets and Helm charts
- CI/CD GitHub Actions workflows for dev/qa/stage/prod
