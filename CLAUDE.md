# CLAUDE.md

This file provides guidance to Claude Code (claude.ai/code) when working with code in this repository.

## Project

Flask microservice for managing a global email blacklist (`pyproject.toml` description). Python ^3.10, dependency management via Poetry (no `poetry.lock` is committed — it's gitignored).

## Commands

### Setup
```bash
poetry install              # installs main + dev dependency groups
```

### Unit tests
```bash
poetry run pytest tests/unit --cov=src --cov-report=term-missing --cov-fail-under=90
poetry run pytest tests/unit/test_blacklist_service.py::TestAddToBlacklist::test_creates_entry_and_returns_confirmation  # single test
```
Unit tests require `DATABASE_URL` and `BEARER_TOKEN` env vars to be set before `src.main` (or anything importing it) is imported — `tests/conftest.py` sets these (`DATABASE_URL=sqlite:///:memory:`) at collection time, before any test module import. If you add a new top-level conftest or change import order, keep this ordering intact.

### Integration tests (Postman/Newman)
The collection lives in `postman/blacklist-app.postman_collection.json` with `postman/blacklist-app.postman_environment.json`. It expects the app running at `baseUrl` (default `http://localhost:5001`) with `BEARER_TOKEN=test-bearer-token`, backed by a real Postgres (or any DB — the collection just drives HTTP).
```bash
poetry run gunicorn -w 2 -b 0.0.0.0:5001 src.main:app &
newman run postman/blacklist-app.postman_collection.json -e postman/blacklist-app.postman_environment.json
```
The suite runs sequentially (order matters): it creates a blacklist entry using a fresh randomly-generated email/UUID per run, then checks it, then hits a duplicate-create to assert the 409 conflict path.

### Running the app locally
```bash
docker-compose up   # app on host port 5001, Postgres 14 on 5433 (mapped), configured via .env (copy from .env.example)
```
`src/main.py` runs `init_db()` + `create_tables()` at **module import time** (not guarded by `if __name__ == "__main__"`), so importing it anywhere requires `DATABASE_URL` to already be a valid, reachable connection string.

## CI

`.github/workflows/tests.yml` has two jobs:
- `unit-tests`: sqlite in-memory DB, runs `pytest tests/unit` with a 90% coverage gate (`--cov-fail-under=90`).
- `integration-tests` (needs `unit-tests`): spins up a real `postgres:14` service container, starts the app with gunicorn in the background, polls `/blacklists/ping` until ready, then runs the Newman collection against it. Uploads `gunicorn.log` and a JUnit `newman-report.xml` as artifacts on any outcome.

## Architecture

Layered structure under `src/`, each layer only talks to the one below it:

```
routes/blacklist_router.py   Flask Blueprint (url_prefix=/blacklists), marshmallow validation, maps
                              domain exceptions -> HTTP status codes, catches everything else as 500
        |
services/blacklist_service.py  business logic, has no knowledge of HTTP or the DB session
        |
repositories/blacklist_repository.py  only place that touches db.session directly
        |
db/models.py + db/database.py   SQLAlchemy model + the shared `db = SQLAlchemy()` singleton
```

Cross-cutting pieces:
- `models/blacklist.py` — marshmallow schemas (`BlacklistCreateSchema`, `BlacklistResponseSchema`, `BlacklistCheckResponseSchema`) used for request validation and response shaping.
- `models/errors.py` — custom exceptions (`BadRequestError`, `NotFoundError`, `UnauthorizedError`, `ConflictError`) that routes catch and translate to status codes.
- `middleware/auth_middleware.py` — hand-rolled `@require_bearer_token` decorator comparing against the `BEARER_TOKEN` env var (there is no JWT/session logic despite `flask-jwt-extended` being listed as a dependency).
- `utils/validation.py` — `get_client_ip` (reads `X-Forwarded-For` for the EB/load-balancer case) and `validate_uuid`.

Notable gotchas:
- Several declared Poetry dependencies (`flask-restful`, `flask-jwt-extended`, `flask-marshmallow`, `marshmallow-sqlalchemy`) are unused in the actual code — don't assume their presence in `pyproject.toml` implies they're wired up anywhere.
- `BlacklistRepository.create()` detects duplicate-email conflicts by string-matching `"unique constraint"` / `"duplicate key"` inside the raised `IntegrityError` message, then raises `ConflictError`; any other `IntegrityError` is re-raised as-is.
- Unit tests mock at the repository/service boundary rather than hitting a real database (see `tests/unit/test_blacklist_repository.py`, `test_blacklist_service.py`); the router tests build a standalone Flask app registering just the blueprint and patch `src.routes.blacklist_router.blacklist_service`, rather than importing the real `src.main` app.
