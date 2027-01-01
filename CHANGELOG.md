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

### Fixed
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
