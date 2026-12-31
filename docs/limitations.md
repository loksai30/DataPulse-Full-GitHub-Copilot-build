# Honest limitations

Implemented and covered by focused automated checks: encrypted credential
storage, source read-only connection mode, dataset discovery, safe aggregate
profiling, selected quality rules, persisted scan history, MAD/relative-change
volume anomaly, alert lifecycle, persistent periodic schedules, manual
lineage, API-key gate, report export, and a guarded bundled-demo reset plus
scenario API for normal operation, row deletion, duplicate probe values, null
spikes, out-of-range numeric values, and an added column.

Verified end-to-end against PostgreSQL in this environment: migration,
source-side discovery/profiling, read-only enforcement, manual and scheduled
scans, check failures, volume anomaly alerts, alert lifecycle, lineage,
reports, Docker Compose service startup, dashboard page loading, and
repeatable demo reset. Fault-scenario mutations are restricted to the bundled
demo DSN and still require a matching quality rule and scan to create a
failure result.

Not implemented: distribution PSI or categorical drift; full freshness,
accepted-value, and regex execution; schema snapshot history/change alerts;
notification email; automatic view dependency inference; impact traversal API;
stale-data and distribution-shift fault scenarios; complete dashboard filtering,
historical time-window selectors, and edit forms for every metadata object.
There is no approximate catalog row count, sampling strategy, retry queue with
bounded retries, audit-event table, or source connection SSL certificate UI.

Exact counts and repeated exact per-column aggregate queries can be expensive
on very large sources. The worker currently holds a database transaction and
schedule lock while scanning. Scheduling is polling, not event-driven. Lineage
is only manually registered. The data quality score is intentionally a simple
ratio. Evaluate the workload and security model before using this demo build
for production datasets.
