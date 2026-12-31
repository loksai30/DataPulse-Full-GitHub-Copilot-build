# DataPulse project plan

## Product scope

DataPulse is a self-hostable PostgreSQL data-quality and observability tool for a
single workspace. The first release focuses on safe read-only source access,
table discovery and profiling, configurable quality rules, historical scans,
durable schedules, explainable volume anomalies, alerts, lineage and CSV/JSON
reports.

## Architecture

- FastAPI owns application behavior and exposes the HTTP API.
- SQLAlchemy and Alembic persist application metadata in PostgreSQL.
- A psycopg source connector uses read-only transactions and quoted identifiers.
- A database-backed worker claims due schedules using `FOR UPDATE SKIP LOCKED`.
- Streamlit is an HTTP-only client of the API.
- A bundled PostgreSQL source and seed script provide a reproducible demo.

## Milestones

- [x] Foundation: configuration, metadata models, migration, API and Compose.
- [x] PostgreSQL connection management and dataset discovery.
- [x] Bounded SQL-based table profiling and historical snapshots.
- [x] Extensible quality rules and scan-result persistence.
- [x] Deterministic volume anomaly detection and alert lifecycle.
- [x] Durable schedules, worker claiming and interrupted-run recovery.
- [x] Manual lineage edges and graph visualization.
- [x] Streamlit pages for overview, sources, datasets, alerts, lineage and reports.
- [x] Quality-check editor, anomaly alerts and guarded failure-simulation page.
- [x] Seeded demo source, repeatable reset, tests and technical documentation.

## Feature checklist

- [x] Encrypted source credentials; never returned by API.
- [x] Read-only PostgreSQL source queries and safe schema/table identifiers.
- [x] Dataset metadata, profile history, checks, scans, alerts and reports.
- [x] Null, uniqueness, accepted-value, numeric-range, regex, freshness,
  row-count and schema validation.
- [x] MAD/relative-change volume anomaly with minimum-history handling.
- [x] Alert deduplication, acknowledgement and resolution.
- [x] Database-backed periodic scan schedules and safe job claims.
- [x] Directed dataset lineage and downstream impact.
- [x] API-key protection on administrative endpoints.
- [x] Docker Compose and automated tests.
- [ ] SMTP delivery and stale-data/distribution-shift failure scenarios.
- [ ] Numeric and categorical distribution drift, advanced statistical profiles,
  and exhaustive end-to-end Docker validation.

## Testing checklist

- [x] Focused unit tests for statistics, rules, anomaly boundaries and encryption.
- [x] API health/authentication tests.
- [x] PostgreSQL integration tests for migration, discovery, profiling, source
  read-only enforcement, scans, schedule worker, alerts, lineage and reports.
- [x] Complete test pass repeated after implementation.
- [x] Docker Compose startup, API readiness, Streamlit page load and bundled
  demo-source workflows verified.

## Known limitations

The initial UI and engine favor safe, bounded operations on small and medium
tables. Some expensive exact aggregates may still be slow on large sources.
Historical anomaly analysis requires several successful scans. Lineage is
explicitly declared rather than inferred comprehensively. The first release
does not provide CDC, email notifications, distribution-drift algorithms,
multi-tenancy, arbitrary SQL rules, or all scenarios in the requested failure
lab. The final delivery report must distinguish verified features from these
limitations.
