# Instructions for coding agents

Follow [CONTRIBUTING.md](CONTRIBUTING.md). These rules are easy to miss:

- Query the database only through `get_tenant_cursor()`. It applies row-level security.
- A new `app.*` table needs a `tenant_id`, a policy, and a grant to `rca_app`. Add a new numbered file in `db_provisioning/db/init/`.
- A new route gets its minimum role in `backend/app/main.py`, or a stricter one on the route.
- A route that calls the model needs `dependencies=model_limit`, and must not block the event loop. Use `run_all` in `backend/app/services/parallel.py`.
- The rating tables are in the backend and in `frontend/src/lib/ratingRules.json`. Change both.
- If you change what a prompt is given, run `uv run demo.py --check`. The stand-in in `demo/model.py` reads the prompts.
- A wizard step gets `{ assessmentId, onValidChange }` and calls `onValidChange(true)` when it is complete.
- Never log passwords, session tokens, or document text.
