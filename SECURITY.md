# Security Policy

## Reporting a vulnerability

Do not file a public GitHub issue for security vulnerabilities.

Use GitHub's [private vulnerability reporting](../../security/advisories/new) (Security tab, "Report a vulnerability"). Include:
- Description of the vulnerability
- Steps to reproduce
- Potential impact

Reports are acknowledged on a best-effort basis.

## Supported versions

Only the current `main` receives security patches.

## Security controls

| Control | Implementation |
|---------|---------------|
| Authentication | Session cookies (httpOnly, secure, sameSite=strict) via Better Auth |
| Authorization | RBAC (`admin`, `delivery_lead`, `analyst`, `viewer`) enforced per router in FastAPI |
| Data isolation | PostgreSQL row-level security on all `app.*` tables. Application queries run as `rca_app`, a role it applies to |
| Input validation | Pydantic models on all API inputs; magic-byte file validation |
| XSS prevention | React output escaping; raw HTML rendering is not used (`dangerouslySetInnerHTML` is absent). DOMPurify is a dependency for any future rich-text feature |
| SQL injection | Parameterized queries through psycopg3, with no string interpolation |
| Rate limiting | slowapi global per-IP default limit (`RATE_LIMIT_DEFAULT`) |
| Security headers | HSTS, X-Frame-Options, X-Content-Type-Options via middleware (no CSP yet) |
| Dependency and code scanning | Dependabot (pip, npm, docker, actions); CodeQL, Trivy, and gitleaks in CI |
