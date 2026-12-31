# DataPulse

**Catch silent data failures before dashboards do.** DataPulse is a Python
application for discovering PostgreSQL datasets, profiling tables, running
quality checks, retaining scan history, and alerting on quality and row-count
problems.

## What works today

- FastAPI management API with configurable `X-API-Key` authentication.
- PostgreSQL source registration with Fernet-encrypted passwords. Passwords
  never appear in returned connection objects.
- Source tests, schema/table/view discovery and bounded-time, read-only SQL
  profiling of row counts, nulls, distinct counts, and numeric/date ranges.
- Persisted profiles, scans, check results, monitor schedules, alerts and
  manual directed lineage.
- Checks: NOT_NULL, NULL_PERCENTAGE, UNIQUE, COMPOSITE_UNIQUE, NUMERIC_RANGE,
  ROW_COUNT and EXPECTED_SCHEMA. Unsupported/deferred check types return
  `SKIPPED` or validation errors; they are never reported as passing.
- Median/MAD plus relative-change row-volume anomaly detection with an explicit
  baseline-learning period.
- Worker-side due-job selection using PostgreSQL `FOR UPDATE SKIP LOCKED`.
- Streamlit HTTP client for connections, datasets, scans, alerts, lineage,
  profiles, quality rules, a guarded demo simulation lab and CSV reports.
- Bundled synthetic customer/order source tables, Docker Compose, Alembic,
  pytest and GitHub Actions.

## Architecture

Screenshot: capture the live Streamlit overview after starting the Compose
stack; no screenshot is included in this repository yet.

```text
Streamlit dashboard --HTTP/X-API-Key--> FastAPI --SQLAlchemy--> metadata PostgreSQL
                                             |
                                             +-- read-only psycopg --> source PostgreSQL
                                                        ^
Persistent schedule table --> worker -------------------+
```

See [architecture](docs/architecture.md), [algorithms](docs/algorithms.md),
[API guide](docs/api_guide.md), and the [interview guide](INTERVIEW_GUIDE.md).

## Run locally with Docker Compose

Requirements: Docker Compose v2 and Python 3.12 (for generating secrets).

```bash
cp .env.example .env
python -m datapulse generate-key
```

Put the generated Fernet key in `.env` as `ENCRYPTION_KEY`, and replace
`API_KEY` with a random long value. The included `.env.example` uses the
development metadata password; override `METADATA_DB_PASSWORD` for non-demo
deployments.

```bash
docker compose up --build
```

Services: dashboard http://localhost:8501, API docs http://localhost:8000/docs,
API readiness http://localhost:8000/ready. The seeded source database is
available inside Compose as `source-db:5432` (`shop`, read-only
user/password `demo_ro` / `demo-readonly`).
Add this PostgreSQL source in Connections to discover its `customers` and
`orders` and `demo_quality_probe` tables. The dashboard's failure lab applies
changes only to the bundled source, then lets you rediscover and scan it. The
demo DB is a public demonstration fixture: never use its credentials for
production.

On the Connections page register it with name `bundled-demo`, host `source-db`,
database `shop`, user `demo_ro`, password `demo-readonly`. Discover its tables.
Add checks to `demo_quality_probe` (NOT_NULL and UNIQUE on `email`, and a
NUMERIC_RANGE on `amount`) and to `orders` (ROW_COUNT). The Failure simulation
lab can then inject an actual duplicate, null spike, invalid amount, schema
column, or row drop; rediscover after the schema scenario and scan to see
persisted results and alerts. Reset rebuilds only the bundled `shop` schema.

Useful operations:

```bash
docker compose logs -f api worker
docker compose exec api alembic upgrade head
DEMO_MODE=true ALLOW_DEMO_SEED=1 \
  DEMO_DATABASE_URL=postgresql://demo_admin:demo-admin-only@localhost:5433/shop \
  .venv/bin/python scripts/seed_demo.py
docker compose down                  # keeps named metadata volume
docker compose down -v               # removes metadata volume; destructive
```

To run outside Compose, install `pip install -e '.[dev]'`, configure
`DATABASE_URL`, `API_KEY`, and `ENCRYPTION_KEY`, apply `alembic upgrade head`,
then run `uvicorn datapulse.api.main:app` and `streamlit run dashboard/app.py`.
Start the worker with `python -m datapulse.scheduler.worker`.

## API quick start

Send `X-API-Key: <API_KEY>` to every `/api/*` endpoint.

```bash
curl -H "X-API-Key: $API_KEY" http://localhost:8000/api/connections
curl -H "X-API-Key: $API_KEY" -H 'Content-Type: application/json' \
  -d '{"name":"demo","host":"source-db","database":"shop","username":"demo_ro","password":"demo-readonly"}' \
  http://localhost:8000/api/connections
```

Then call `POST /api/connections/{id}/test`, `POST
/api/connections/{id}/discover`, create a rule through `POST
/api/checks?dataset_id={id}`, and run `POST /api/datasets/{id}/scan`.
API reference and examples: [API guide](docs/api_guide.md).

## Source safety and credentials

Source connections are always established using PostgreSQL read-only
transactions, short connection timeouts and a configurable statement timeout.
Identifiers are quoted with psycopg's `Identifier`; query values use bound
parameters. For actual deployments create a source role with `CONNECT` and
`USAGE` plus `SELECT` only on selected schemas/tables. The connector does not
provide a write path. Protect `.env`, use a proper encryption key backup, and
restrict network access to the metadata database.

## Tests and checks

```bash
pytest --cov=datapulse --cov-report=term-missing
ruff check .
```

Unit tests do not require a database. For PostgreSQL source integration tests:

```bash
docker compose -f docker-compose.test.yml up -d
DATABASE_URL=postgresql+psycopg://datapulse:test-only@localhost:55432/datapulse_test \
  .venv/bin/alembic upgrade head
TEST_SOURCE_DATABASE_URL=postgresql://demo_ro:demo-readonly@localhost:55433/shop \
  .venv/bin/pytest
docker compose -f docker-compose.test.yml down
```

The final verification report distinguishes checks actually executed from
environment blockers; successful unit tests alone are not full integration.

## Product limitations

This is a first-release portfolio implementation. It does not yet include
distribution-drift statistics, fully implemented accepted-value/regex/
freshness checks, SMTP, a mutation-based scenario lab, view lineage inference,
row-count approximate catalog mode, schema-history snapshots, or a full
dashboard for every backend capability. Profiles use exact counts and per
column aggregates with statement timeouts; full exact aggregation can be costly
on large tables. Schedules use a simple polling worker. History-based anomaly
detection needs multiple successful scans. Review [known limitations](docs/limitations.md)
before presenting functionality.

## Repository

```text
datapulse/       FastAPI, SQLAlchemy metadata, connector, rules, scheduler
dashboard/       Streamlit UI and HTTP API client
docker/          PostgreSQL demo seed
scripts/         guarded demo seed utility
tests/           unit and API tests
docs/            implementation and operation guides
```

## Roadmap

See [PROJECT_PLAN.md](PROJECT_PLAN.md) for completed milestones, deferred
features, test status, and limitations.
