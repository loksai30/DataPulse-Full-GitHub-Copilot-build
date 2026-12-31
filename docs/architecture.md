# Architecture

DataPulse is a single-workspace application with three Python application
processes and two logically distinct PostgreSQL databases.

- **FastAPI (`datapulse/api`)** validates HTTP input, authenticates API-key
  requests, coordinates services, and serializes responses. Streamlit never
  accesses metadata or source databases directly.
- **Dashboard (`dashboard`)** calls the API over HTTP. It renders actual
  connection, scan, profile, alert, and lineage data returned by the backend.
- **Worker (`datapulse/scheduler`)** polls persisted `MonitorSchedule` records.
  It claims an eligible schedule in a database transaction with
  `SELECT ... FOR UPDATE SKIP LOCKED`, updates the next due time, runs the
  checks, persists the profile and result, and commits. Other workers skip
  locked schedules. A stale lock can be recovered after restart.
- **Metadata PostgreSQL** stores encrypted source metadata, discovered datasets,
  monitor schedules, check definitions, scans, results, profiles, alerts, and
  lineage. Alembic owns schema evolution.
- **Source PostgreSQL** contains user data. psycopg connections set
  `default_transaction_read_only=on`, use connection and statement timeouts,
  and only run read queries. SQL identifiers use psycopg `Identifier`.
- **Demo mutation service** is the sole source write path. It validates a
  dedicated bundled demo DSN (host/database/port/account plus `DEMO_MODE`)
  before applying fixed allowlisted SQL scenarios. It does not accept a source
  connection ID or arbitrary SQL. Normal monitoring always uses the separate
  read-only connection.

## Scan flow

1. A manual API request or due schedule starts a `ScanRun`.
2. The connector counts source rows and computes per-column null/distinct and
   numeric/date min/max/mean/stddev aggregates without copying source records.
3. Enabled rules evaluate the profile. Unique checks use a grouped count on the
   source and only return duplicate-group counts.
4. Results and a historical `DatasetProfile` are persisted.
5. Active alerts are fingerprinted by dataset/check category. Repeated failures
   update an existing alert; a healthy check resolves the active alert.
6. With sufficient profile history, row count is compared to the historical
   median and MAD. Anomalies generate a deduplicated alert.

## Failure handling and transactions

Manual scans persist a failed run and a sanitized failure alert when source
execution raises. Worker transactions hold a schedule row lock while its scan
is running; this protects against duplicate execution but means long scans
retain a metadata transaction. A production-scale queue would likely split job
claims from execution using explicit leases and bounded retries.

## Lineage

Lineage edges represent directed upstream-to-downstream dataset dependencies.
The initial release supports manual edges only; downstream impact traversal and
view parsing are not implemented. Relationships should be treated as partial
knowledge, not authoritative end-to-end pipeline lineage.
