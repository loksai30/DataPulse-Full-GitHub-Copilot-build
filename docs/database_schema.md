# Metadata schema

The initial Alembic migration creates:

- `source_connections`: source endpoints and Fernet-encrypted password.
- `datasets`: discovered schema/table names, columns and monitoring state.
- `dataset_profiles`: timestamped row counts, safe aggregate profile JSON and
  optional quality score.
- `check_definitions`: dataset-scoped rule configuration.
- `scan_runs`: durable run state and completion/error timestamps.
- `check_results`: structured outcomes for each rule execution.
- `alerts`: deduplicated lifecycle records.
- `monitor_schedules`: durable interval and due time used by the worker.
- `lineage_edges`: directed upstream/downstream dataset references.

Foreign keys cascade metadata cleanup with source/dataset deletion. Indexes
cover connection/dataset IDs, scan/profile time, alert status/severity, and
schedule due time. `DatasetProfile.profile` contains aggregates only, not rows.
