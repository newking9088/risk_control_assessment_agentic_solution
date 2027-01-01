# Contributing

Use only made-up organizations, people, and documents, in code, issues, tests, and screenshots. Never add employer or customer material. Report security problems privately, as described in the [security policy](SECURITY.md).

## Before you start

- Ask questions in [Discussions](../../discussions).
- A small fix, such as a typo or an obvious bug, can go straight to a pull request.
- For a substantial change, such as a new dependency, open an issue and agree on the approach first.
- If someone else opened the issue, comment on it before you start, so that two people do not do the same work.

## How work moves

1. Open an [issue](../../issues) with the bug or feature template. Say how you will know it works.
2. A maintainer labels it and adds it to the project board.
3. Create a short-lived branch from the current `main`, named with the issue number and a short name, such as `12-save-slider`.
4. Open a draft [pull request](../../pulls) and fill in the template.
5. When [CI](../../actions) passes and you have reviewed your own diff, mark it ready for review.
6. A maintainer reviews it and merges it, and the branch is deleted. See [How I run this repository](docs/how-i-work.md).
7. Changes reach users in a [release](../../releases). See [Releasing](docs/releasing.md).

## Link a pull request to its issue

- Use `Closes`, `Fixes`, or `Resolves` in the description, followed by the issue number: `Closes #2`.
- Repeat the keyword for each issue: `Closes #2, closes #3`.
- For partial work, write `Refs #2`, which links without closing.

## Set up

To try the platform, run `uv run demo.py`. To change it, you need Docker, [uv](https://docs.astral.sh/uv/), Node 22, and `make`. On Windows, use Git Bash or WSL.

1. Create the settings files. The defaults work.

   ```bash
   cp .env.example .env
   cp backend/.env.example backend/.env
   cp auth-service/.env.example auth-service/.env
   ```

2. Set `BETTER_AUTH_SECRET` in `auth-service/.env` to the output of `openssl rand -hex 32`.
3. To use a model, set `OPENAI_API_KEY` in `backend/.env`.
4. Install, create the database, and start:

   ```bash
   make install
   make db-fresh
   make start
   ```

5. Open http://localhost:3000. The [README](README.md#run-it) lists the accounts.

Before you open a pull request:

```bash
make test
make lint
uv run demo.py --check     # a whole assessment
uv run demo/pages.py --new # every page and a new assessment, in Chrome
```

The backend tests use the real PostgreSQL and Redis from `make db-up`.

## What a good change includes

- One self-contained change, small enough to review in one sitting.
- A test that fails without the change.
- Row-level security on any new `app.*` table.
- Updated docs, and a [decision record](docs/ADR) if you change how the system is designed.
- A line under `Unreleased` in [CHANGELOG.md](CHANGELOG.md), if someone using the project would notice.
- A short commit message that starts with a verb, such as `Save a rating set with the keyboard`.

## Labels

| Label | Used for |
|---|---|
| `bug` | Something does not work as documented |
| `enhancement` | A new feature or an improvement |
| `security` | Safety, privacy, or access control |
| `evaluation` | Model quality and how it is measured |
| `accessibility` | Barrier affecting people with disabilities |
| `documentation` | Docs only |
