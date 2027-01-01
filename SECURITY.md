# Security Policy

## Reporting a vulnerability

Do not file a public GitHub issue for security vulnerabilities.

Use GitHub's [private vulnerability reporting](../../security/advisories/new) (Security tab, "Report a vulnerability"). Include:
- Description of the vulnerability
- Steps to reproduce
- Potential impact

Reports are acknowledged on a best-effort basis.

## Supported versions

Only the latest release receives fixes.

## Dependency findings

A [weekly and per-change scan](.github/workflows/scan.yml) reports high and critical vulnerabilities in the locked dependencies. It does not block a merge. Each finding is handled in one of two ways:

- Fix it by updating the dependency.
- If it can't be fixed or does not apply, record it in `.trivyignore.yaml` with a `statement` giving the reason and an `expired_at` review date.

## Security controls

| Control | Implementation |
|---------|---------------|
| Authentication | Session cookies (httpOnly, secure, sameSite=strict) via Better Auth |
| Authorization | RBAC (`admin`, `delivery_lead`, `analyst`, `viewer`) enforced per router in FastAPI |
| Data isolation | PostgreSQL row-level security on all `app.*` tables. Application queries run as `rca_app`, a role it applies to |
| Accounts | Created by an administrator. Public sign-up is off, and a request can't set a role or a tenant |
| Audit | One row for each change that a signed-in person makes, in a table that the application can't change or delete from. Sign-ins are not recorded yet ([#52](../../issues/52)) |
| Input validation | Pydantic models on all API inputs; uploads checked by type and first bytes |
| XSS prevention | React output escaping; raw HTML rendering is not used (`dangerouslySetInnerHTML` is absent) |
| SQL injection | Parameterized queries through psycopg3, with no string interpolation |
| Request limits | One for each address (`RATE_LIMIT_DEFAULT`), and a lower one for each session on the steps that call the model (`RATE_LIMIT_LLM`) |
| Security headers | HSTS, X-Frame-Options, X-Content-Type-Options via middleware (no CSP yet) |
| Dependency and code scanning | Dependabot (pip, npm, docker, actions); GitHub's default CodeQL setup; Trivy and gitleaks in CI |
