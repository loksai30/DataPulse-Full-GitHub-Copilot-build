# DataPulse interview guide

This guide describes the checked-in implementation, not a hypothetical
roadmap. If a capability is listed as deferred in `docs/limitations.md`, say so
clearly in an interview.

## A. Product and end-to-end flow

DataPulse periodically checks PostgreSQL datasets for observable quality
signals. The API stores only aggregate results and operational metadata. A
registered source is tested, discovered, selected, profiled, checked, and
persisted. The dashboard reads the API. Schedules survive restarts because
they are rows in metadata PostgreSQL, not Python timers.

FastAPI provides request validation/OpenAPI; SQLAlchemy maps metadata; Alembic
versions it; psycopg handles source-specific SQL; Fernet protects credentials;
Streamlit gives a Python-only UI; PostgreSQL transactions and row locks
coordinate the worker.

## B. Architecture walkthrough

- `datapulse/api/main.py`: HTTP endpoints, Pydantic request bodies,
  authentication, source CRUD/discovery, scan/history, alerts, lineage and CSV
  reports.
- `datapulse/database/models.py`: relational metadata records and indexes.
- `datapulse/connectors/postgres.py`: source connections, discovery, quoted
  identifiers and aggregate SQL.
- `datapulse/services/scans.py`: profile/check persistence and alert
  synchronization.
- `datapulse/quality/engine.py`: implemented rule evaluation and score.
- `datapulse/anomaly/volume.py`: robust volume baseline.
- `datapulse/scheduler/worker.py`: persistent job selection and stale lock
  recovery.
- `datapulse/core/security.py`: Fernet key validation, encryption and
  decryption.
- `dashboard/api_client.py` and `dashboard/app.py`: HTTP-only Streamlit client
  and pages.

Metadata and source data are separate databases. The connector asks
information_schema for relation/column metadata and composes SQL using trusted
Identifier objects. User values use bound parameters. It sets read-only mode
and statement timeout. Source records are never copied to metadata.

## C. Algorithms, examples, and caveats

Null percentage is `100 * null_count / row_count`. For 1,000 records and 25
nulls, it is 2.5%. Exact DISTINCT and aggregate work may be expensive.

Duplicate detection groups by the selected column(s), retaining groups with
more than one row. If two orders share the same order ID, the duplicate-group
count is one; this is not necessarily the total excess-row count.

For volume history `[100, 102, 98, 101, 99]`, median is 100; absolute
deviations `[0,2,2,1,1]` give MAD 1. A current value of 20 has an 80% relative
change and is well beyond a six-scaled-MAD tolerance, so it is anomalous.
With fewer than three observations it reports learning instead. Zero MAD uses
a percentage-based fallback. Zero baselines require special handling.
Nonstationary seasonality can cause false positives; production detectors
should compare similar time-of-week windows.

The score is `100 * passed / (passed + failed)`. Three passes and one failure
score 75. Skipped/errors are excluded, and no applicable rules means no score.
It is a local summary, not an objective industry standard.

PSI formula, although a common drift technique, is documented but not
implemented. Freshness/regex/accepted values are not currently passing
evaluations. Do not claim these algorithms exist in the running product.

Alert fingerprints are stable per dataset/check. A continuing failure updates
an active alert; passing resolves it. One trade-off is that all failures of the
same rule category share a fingerprint.

## D. Backend and database concepts

**FastAPI** inspects type annotations and Pydantic models to validate payloads
and publish OpenAPI. **REST** uses resource-oriented routes and status codes.
**SQLAlchemy** models metadata and session transactions. **Pydantic** validates
input structures. **Alembic** applies reviewed schema revisions in order.

A transaction makes metadata changes atomic. PostgreSQL connection pooling
reuses metadata DB connections. The source connector opens short psycopg
connections and sets read-only transactions; this defense-in-depth does not
replace a least-privilege source role.

The worker locks an eligible schedule with `FOR UPDATE SKIP LOCKED`, preventing
two workers from claiming the same row simultaneously. Schedule state lives in
PostgreSQL and therefore survives process restarts. A stale lock can be reset
and running scans marked interrupted. Current worker transaction scope is
simple but holds the lock for the duration of profiling; lease-based claims
would be a better long-running-job design.

## E. Data engineering concepts

Profiling summarizes row volume and column aggregates. Quality rules express
expectations about completeness, uniqueness, validity, volume and schema.
Freshness asks how old the newest event time is. Schema evolution includes
columns/types/nullability changes. Distribution drift compares populations
across time. Pipeline monitoring repeatedly checks observable outputs.
Lineage describes dependencies so failures can inform downstream owners.
Baselines require enough comparable historical observations.

## F. Interview questions and suggested answers

### Basic (30)

1. **What problem does DataPulse solve?** It surfaces table quality and volume
   changes before consumers notice broken reporting.
2. **Why is data observability useful?** Pipelines can succeed operationally
   while producing incomplete or stale datasets.
3. **What is a dataset here?** A discovered PostgreSQL table or view.
4. **What is a profile?** A timestamped collection of row and column
   aggregates.
5. **What does NOT NULL check?** Whether selected-column null percentage is
   within its allowed limit.
6. **How is a source added?** The API validates connection fields, encrypts the
   password and persists metadata.
7. **Are passwords returned?** No; serializers omit encrypted credentials.
8. **Where are user records stored?** They remain in the source database.
9. **How is data protected from writes?** Source transactions are read-only and
   identifiers are quoted.
10. **Why use a separate metadata database?** To isolate monitoring state from
    the database being observed.
11. **What is a scan?** One profile and configured rule execution with a
    persisted run/result history.
12. **What does an alert represent?** An active deduplicated failure that can
    be acknowledged or resolved.
13. **What are alert states?** OPEN, ACKNOWLEDGED and RESOLVED.
14. **What does learning mean?** Not enough previous scans exist to judge
    volume reliably.
15. **What is lineage?** Directed upstream/downstream dataset relationships.
16. **Is lineage automatic?** No, current relationships are manually
    configured.
17. **What is the dashboard framework?** Streamlit calling the API over HTTP.
18. **What is the backend framework?** FastAPI.
19. **How is metadata mapped?** SQLAlchemy models.
20. **How are schema changes applied?** Alembic migrations.
21. **What is the row-count metric?** Exact COUNT(*) in this implementation.
22. **What is a null percentage?** Null count divided by row count times 100.
23. **What is a duplicate group?** A selected-key group containing multiple
    records.
24. **What is the quality score?** Passed checks over passed-plus-failed,
    times 100.
25. **Are skipped checks counted?** No, they are not applicable evidence.
26. **What does an API key do?** Gates administrative API endpoints.
27. **What does health check mean?** `/health` reports liveness.
28. **What does readiness mean?** `/ready` confirms metadata DB access.
29. **How are reports exported?** Stored results serialize to JSON or CSV.
30. **What is a known limitation?** Drift statistics and full freshness checks
    remain unimplemented.

### Intermediate (30)

31. **Why use PostgreSQL read-only transactions?** It adds a safety barrier
    beyond source-role permissions.
32. **How are SQL identifiers protected?** psycopg `Identifier` safely quotes
    schema/table/column names.
33. **How are values protected?** Bound parameters, rather than string
    interpolation.
34. **Why not load whole tables into Pandas?** Memory use is unbounded; SQL
    aggregates return only compact statistics.
35. **What is the query timeout for?** To bound resource use and stuck source
    scans.
36. **What makes the scheduler durable?** Its next-run time and state are
    database rows.
37. **Why `SKIP LOCKED`?** Concurrent workers skip rows already claimed by a
    peer rather than waiting and duplicating work.
38. **How are continuing alerts deduplicated?** A stable hash on dataset and
    check category locates an existing active record.
39. **How does automatic resolution work?** A subsequent passing result
    resolves the matching active alert.
40. **Why preserve resolved alerts?** To keep incident history.
41. **What does MAD measure?** Median absolute deviation from a median
    baseline, robust against outliers.
42. **Why median instead of mean?** Median is less affected by extreme scans.
43. **Why scale MAD by 1.4826?** It estimates standard deviation under normality.
44. **How is zero MAD handled?** A relative tolerance with a minimum one-row
    fallback avoids division by zero.
45. **What happens with zero baseline?** Nonzero current volume has infinite
    relative deviation.
46. **How are empty tables handled?** Row count is zero; null percentage is
    zero; no distribution claim is made.
47. **Why use Pydantic?** It validates and documents request shapes.
48. **Why use Alembic instead of startup table creation?** Versioned,
    repeatable schema evolution is explicit.
49. **Why encrypt credentials at rest?** A metadata dump should not directly
    expose source passwords.
50. **What is Fernet?** Authenticated symmetric encryption; key management is
    externalized to environment configuration.
51. **What happens if the encryption key changes?** Existing encrypted
    passwords cannot be decrypted without the original key.
52. **Why do source and metadata databases differ?** Different trust and
    lifecycle boundaries.
53. **Why do exact counts have cost?** PostgreSQL may scan the relation rather
    than return a constant-time total.
54. **What false positives can MAD create?** Seasonal or legitimate step
    changes can diverge from historical values.
55. **How would you reduce seasonal false positives?** Compare matching
    weekday/hour buckets and account for pipeline schedules.
56. **What API pagination is available?** Bounded limit/offset on several list
    routes.
57. **How does Streamlit avoid duplicating business logic?** It uses a small
    HTTP-only client.
58. **What should a production source role receive?** Only CONNECT, schema
    USAGE and table SELECT needed for monitoring.
59. **How are scans recorded on errors?** Failed run status and sanitized error
    category are persisted.
60. **What is the alert fingerprint trade-off?** Similar category failures
    collapse into one active alert per dataset.

### Advanced (20)

61. **Can this scheduler guarantee exactly-once execution?** It prevents
    concurrent double claims, but a crash around source execution and commit
    still requires idempotency/recovery semantics.
62. **How would you improve long-running locks?** Commit an expiring lease
    first, execute outside the claim transaction, and fence stale workers.
63. **Why not CDC?** Scheduled polling is simpler for a first self-hosted
    release but trades latency and scan cost for implementation simplicity.
64. **How would you support millions of rows?** Use catalog estimates,
    incremental aggregates, sampling, partitions and workload limits.
65. **How to add numeric drift?** Persist comparable histograms, bin consistently
    and calculate PSI or another documented distance.
66. **How to add categorical drift privately?** Store stable salted hashes and
    frequencies, with key rotation and privacy review.
67. **What can break hash comparability?** Salt/key changes and normalization
    changes require versioned hash policy.
68. **How would you make credential encryption robust across replicas?** Share a
    managed secret/key source and rotate with key IDs and re-encryption.
69. **How to prevent API-key timing leaks?** Compare with constant-time
    `secrets.compare_digest` and rotate/store keys safely.
70. **What API risks remain?** Basic shared-key authentication lacks identity,
    fine-grained authorization, rate limiting, and audit attribution.
71. **How could source SQL cost be constrained?** Statement timeout, role
    limits, sampling/estimates, concurrency caps and per-source budgets.
72. **Why can `COUNT(DISTINCT)` be costly?** It requires deduplication and
    potentially sorting or hash aggregation.
73. **How to model check evolution?** Version rule config schemas and persist
    the exact evaluated definition version with each result.
74. **How to make scans idempotent?** Use run idempotency keys and uniquely
    keyed job windows; reconcile profiles/results transactionally.
75. **How would you avoid N+1 API queries?** Eager-load relations and aggregate
    counts in grouped SQL.
76. **Why can current alert resolution be ambiguous?** Fingerprints use a
    category key; parameterized checks need stable check-definition IDs.
77. **How to detect schema changes?** Persist ordered schema snapshots and diff
    type/nullability/name changes with compatibility classification.
78. **How do you represent incomplete lineage?** Mark edge provenance and
    confidence, and show that unknown dependencies may exist.
79. **How would you test worker concurrency?** Run competing workers against a
    real PostgreSQL service and assert one claimed scan per due schedule.
80. **What is your most important honest trade-off?** The current first release
    proves the durable API/scan workflow but does not implement the complete
    requested drift and demo simulation feature set.

## G. Walkthrough and trade-offs

Start at `datapulse/api/main.py`, follow `run_scan` in
`datapulse/services/scans.py`, then trace profiling through
`datapulse/connectors/postgres.py`. For a scheduled run, inspect
`datapulse/scheduler/worker.py`. For the math, read
`datapulse/anomaly/volume.py`. For the UI, follow dashboard actions through
`dashboard/api_client.py`.

PostgreSQL provides transactions and portable local operation. FastAPI is
typed and generates API documentation. Streamlit minimizes front-end
maintenance. Polling is easier than CDC but adds scan delay and query load.
Exact counts are understandable but expensive. Manual lineage is honest but
incomplete. The design can scale toward separate job leases, source-specific
limits, incremental profiling, richer identity/access policy, and event
ingestion without claiming those are implemented now.
