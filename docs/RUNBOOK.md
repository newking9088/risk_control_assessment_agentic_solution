# Runbook

## Demo

```bash
uv run demo.py           # start
uv run demo.py --stop    # stop, and keep the data
uv run demo.py --reset   # stop, and delete the data
docker compose -p rca-demo logs --tail 100   # what each part says
```

## Development

Follow [Set up](../CONTRIBUTING.md#set-up) once. Then:

| Command | What it does |
|---|---|
| `make start` | Starts PostgreSQL, Redis, the sign-in service, the backend, and the pages, and reloads on a change |
| `make stop` | Stops them all |
| `make logs` | Shows the logs, which are in `/tmp/rca-*.log` |
| `make db-fresh` | Deletes the database and creates it again, with the demo accounts |
| `make db-schema` | Applies every SQL file again. Use it after pulling a change to the tables |
| `make test`, `make lint` | Run the tests, or the checks of style and types |

On Windows, use Git Bash or WSL. `make start` and `make stop` need a Unix shell.

## Health

```bash
curl http://localhost:8000/api/health    # backend
curl http://localhost:3001/health        # sign-in service
```

The backend's answer names the state of the database and Redis.

## Problems

| What you see | Cause and fix |
|---|---|
| Docker can't find a port, or `port is already allocated` | Another program uses it. For the demo, set `RCA_PORT` |
| `Invalid email or password` for a demo account | The accounts are missing. Run `make db-seed` |
| `connection refused` from the backend | PostgreSQL is not ready. Run `make db-up` and wait for `docker compose ps` to say `healthy` |
| 403 on every request | The user has no tenant, or the role is too low. See [API](API.md) |
| 429 | The caller is over the limit. See `RATE_LIMIT_DEFAULT` and `RATE_LIMIT_LLM` in `backend/.env.example` |
| `permission denied for table` | A new table needs a grant to `rca_app`, the role that queries run as. See `017_tenant_isolation.sql` |
| The questionnaire says that the model gave no answers | `OPENAI_API_KEY` is missing or wrong, or `OPENAI_API_URL` does not end in `/v1` |

## Growing

- `WEB_CONCURRENCY` sets the number of backend processes. Each counts requests on its own, so more processes allow more requests.
- `DB_POOL_MIN` and `DB_POOL_MAX` set the database connections of each process.
- More than one backend server needs shared storage for uploaded files ([#53](../../../issues/53)).
