# DataPulse runbook

This runbook covers a clean local start, a real demo scan, automated checks,
and safe shutdown. The supported simplest path is Docker Compose; it runs the
metadata database, bundled source database, migrations, API, worker, and
dashboard together.

## 1. Prerequisites

- Docker Engine with Docker Compose v2.
- Python 3.12 (used for generating an encryption key and local test commands).
- Ports `8000`, `8501`, and `5433` available on the host for the demo stack.

From the repository root, confirm the tools are installed:

```bash
docker info
docker compose version
python --version
```

## 2. Configure secrets

Create a local environment file. It is ignored by Git:

```bash
cp .env.example .env
```

Generate a Fernet-compatible encryption key using only the Python standard
library:

```bash
python -c "import base64, secrets; print(base64.urlsafe_b64encode(secrets.token_bytes(32)).decode())"
```

Open `.env` and replace:

- `ENCRYPTION_KEY` with the generated key.
- `API_KEY` with a separate random value, for example the output of
  `python -c "import secrets; print(secrets.token_urlsafe(32))"`.
- `METADATA_DB_PASSWORD` with a unique local password. Use only letters,
  numbers, hyphens, and underscores so it can safely be embedded in the
  PostgreSQL URL used by Compose.

Keep `.env` and the encryption key private. Losing the encryption key makes
stored source passwords undecryptable. The bundled demo database credentials
are fixed and public by design; use them only with the bundled demo database.
Keep `METADATA_DB_PASSWORD` stable while reusing the metadata volume:
PostgreSQL uses it when initializing a new volume and does not rotate an
existing database user's password when the environment variable changes.
Changing only `.env` on an existing install will break API and migration
database connections. Rotate the database role password and application
configuration together, or back up any needed data before intentionally
reinitializing the volume.

## 3. Build and start the application

Run this from the repository root:

```bash
docker compose up --build -d
docker compose ps
```

Wait until `db` and `source-db` are healthy, `migrate` has exited successfully,
and `api`, `worker`, and `dashboard` are running. If startup fails, inspect:

```bash
docker compose logs --tail=100 migrate api worker dashboard
docker compose logs --tail=100 db source-db
```

Check application readiness and open the dashboard:

```bash
curl --fail http://localhost:8000/health
curl --fail http://localhost:8000/ready
```

- Dashboard: <http://localhost:8501>
- Interactive API documentation: <http://localhost:8000/docs>
- API readiness: <http://localhost:8000/ready>

The health endpoint should return `{"status":"ok"}` and readiness should
return `{"status":"ready"}`. If either is unavailable, inspect the service
logs before proceeding.

## 4. Register and scan the bundled PostgreSQL demo

1. In the dashboard, open **Connections** and register the bundled source:
   - Connection name: `bundled-demo`
   - Host: `source-db`
   - Port: `5432`
   - Database: `shop`
   - Username: `demo_ro`
   - Password: `demo-readonly`
   - SSL mode: `prefer`
2. Select **Test connection**, then **Discover tables**.
3. Open **Datasets** and scan `public.customers`, `public.orders`, or
   `public.demo_quality_probe`. Profiles and scan results are read from the
   running databases; they are not generated chart fixtures.
4. Open **Quality checks** and create checks for the demo probe table:
   - `NOT_NULL` on `email`
   - `UNIQUE` on `email`
   - `NUMERIC_RANGE` on `amount` (minimum `0`)
   You can also create a `ROW_COUNT` check for `orders` with a minimum of
   `1000`.
5. Return to **Datasets** and scan the table again. Inspect the result in
   **Scan history** and the corresponding active incident in **Alerts**.

The bundled source is seeded the first time its database volume is created.
The host-side PostgreSQL port is bound to `127.0.0.1:5433`; from the API and
dashboard containers its hostname is `source-db`.

## 5. Exercise the failure simulation lab

1. In **Failure simulation lab**, choose a scenario and select **Apply
   scenario**.
2. If the scenario changes a table's shape, use **Refresh bundled demo
   discovery**.
3. Select the affected demo dataset, click **Scan demo dataset**, and inspect
   the scan result and alert.
4. Choose **Reset bundled demo data** when finished. Reset recreates only the
   bundled `shop` schema; it does not target registered external connections.

The lab's mutations are intentionally limited to the configured bundled demo
database. Do not change the hard-coded demo target guard or use the fixed demo
credentials for a real database.

## 6. Run checks and tests

### Fast local checks

Create a virtual environment and install the pinned development dependencies:

```bash
python -m venv .venv
. .venv/bin/activate
python -m pip install -e '.[dev]'
ruff check .
ruff format --check .
python -m compileall -q datapulse dashboard tests scripts
pytest --cov=datapulse --cov-report=term-missing
```

The three PostgreSQL integration tests are skipped unless all integration
database URLs are set. Unit, API-authentication, credential-storage, and
dashboard import tests run without the test databases.

### Full PostgreSQL integration suite

These are disposable local test databases on ports `55432` and `55433`, separate
from the application/demo databases. The integration workflow mutates its
test source through the explicitly local `demo_admin` account and restores
the fixture data during teardown. Never point these test URLs at production
or another valuable database.

Start and wait for both test databases:

```bash
docker compose -f docker-compose.test.yml up -d --wait
```

From the same shell, set test-only connection values, apply the metadata
migration, and run all tests:

```bash
export DATABASE_URL='postgresql+psycopg://datapulse:test-only@localhost:55432/datapulse_test'
export API_KEY='integration-key'
export TEST_SOURCE_DATABASE_URL='postgresql://demo_ro:demo-readonly@localhost:55433/shop'
export TEST_SOURCE_ADMIN_URL='postgresql://demo_admin:demo-admin-only@localhost:55433/shop'
alembic upgrade head
pytest --cov=datapulse --cov-report=term-missing
```

The test suite checks API authentication, credential encryption and response
redaction, real source discovery/profiling, read-only enforcement, expected
schema changes, data-quality failures, volume alerts, schedules, lineage, and
report output. A successful run prints the test summary with zero failures;
the three integration tests should run rather than show as skipped.

Stop only the disposable test services when done:

```bash
docker compose -f docker-compose.test.yml down
```

## 7. Optional API smoke test

Set `API_KEY` in the shell to the same value configured in `.env`, then list
registered connections:

```bash
export API_KEY='the-value-you-set-in-.env'
curl --fail -H "X-API-Key: $API_KEY" http://localhost:8000/api/connections
```

Every administrative `/api/*` endpoint requires this header. Do not put an
actual production API key directly in shell history or shared terminal logs.

## 8. Stop the application safely

Stop the app without deleting database volumes:

```bash
docker compose down
```

This retains metadata history and the demo database for the next start. To
start again, repeat `docker compose up -d`. To follow logs while it runs, use
`docker compose logs -f api worker dashboard`.

**Destructive cleanup:** `docker compose down -v` deletes the persistent
metadata and demo database volumes, including stored scan history, registered
connection metadata, and demo source state. Run it only when you explicitly
intend to erase that local data.
