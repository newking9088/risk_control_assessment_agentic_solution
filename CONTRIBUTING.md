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
6. A maintainer reviews it and merges it, and the branch is deleted.

## Link a pull request to its issue

- Use `Closes`, `Fixes`, or `Resolves` in the description, followed by the issue number: `Closes #2`.
- Repeat the keyword for each issue: `Closes #2, closes #3`.
- For partial work, write `Refs #2`, which links without closing.

## Set up

You need Docker, Python 3.13 with [uv](https://docs.astral.sh/uv/), and Node 22. See the [README](README.md) to run the whole application.

```bash
make install      # install all dependencies
make db-up        # start PostgreSQL and Redis
make db-schema    # create the tables
make test         # backend and frontend tests
make lint         # ruff and ESLint
```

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
