
# PROJECT: DATAPULSE
# Data Quality, Data Observability & Pipeline Monitoring Platform

Act as a senior Python backend engineer, data engineer, database architect, QA engineer, and product engineer.

Your task is to BUILD a complete, functional, portfolio-grade software product called DataPulse.

Do not merely produce a project plan, architecture proposal, code snippets, or a basic prototype. Create the actual application, implement the features, run it, test it, find defects, fix them, and verify the final result.

The finished application must be understandable enough for a computer science student to explain its architecture, implementation, algorithms, design decisions, and trade-offs in a technical interview.

============================================================
1. PRODUCT VISION
============================================================

Product name: DataPulse

Tagline: Catch silent data failures before dashboards do.

Problem:

Organizations depend on data pipelines to populate analytics tables, reporting systems, dashboards, and business intelligence tools.

These pipelines can silently produce:
- Missing records.
- Duplicate records.
- Unexpected null values.
- Incorrect values.
- Schema changes.
- Stale data.
- Sudden row-count drops or increases.
- Unexpected changes in data distributions.
- Broken upstream dependencies.

A dashboard may continue displaying results even when the underlying data is incomplete or incorrect.

DataPulse should monitor PostgreSQL databases, discover datasets, profile their data, validate quality rules, track historical changes, detect anomalies, and alert users about potential problems.

Primary value proposition:

Identify data-quality problems as early as possible and help users understand which downstream datasets and reporting components may be affected.

Target users:
- Data engineers.
- Backend engineers.
- Analytics engineers.
- Data analysts.
- Engineering teams operating data pipelines.

This is a single-workspace, self-hostable product for the first release. Do not waste time implementing enterprise multi-tenancy or complicated organization-management systems.

============================================================
2. NON-NEGOTIABLE DEVELOPMENT REQUIREMENTS
============================================================

A. Python-only application

All application logic must be written in Python.

Use Python for:
- Backend.
- Frontend/dashboard.
- Database operations.
- Scheduling.
- Data profiling.
- Validation.
- Anomaly detection.
- Alert generation.
- Reports.
- Lineage processing.

Do not build a React, Next.js, Angular, Vue, or Node.js application.

HTML/CSS generated or used internally by Streamlit is acceptable, but do not introduce a separately maintained JavaScript frontend.

B. Build a genuine application

The result must contain:
- A functional backend.
- A working dashboard.
- Persistent storage.
- A working PostgreSQL source connector.
- Actual data-quality checks.
- Historical scan results.
- Working scheduled monitoring.
- Anomaly detection.
- Alert management.
- Data lineage.
- A realistic demo environment.
- Automated tests.
- Complete documentation.

Do not create buttons that only display placeholder success messages.

Do not create fake charts populated with hardcoded random numbers.

Every important displayed metric must come from actual application data or the seeded demonstration database.

C. Maintain understandable engineering

Prefer simple, well-separated modules over unnecessarily complicated architecture.

Do not introduce:
- Kafka.
- Kubernetes.
- Spark.
- Hadoop.
- LangChain.
- LLM integrations.
- Neo4j.
- Celery.
- Redis.
- Microservices beyond the separate API, dashboard, worker, and database processes.
- Unnecessary cloud services.

The first release must run locally through Docker Compose.

D. Use real engineering practices

Use:
- Proper database transactions.
- Database migrations.
- Secure credential management.
- Input validation.
- Error handling.
- Structured logging.
- Reusable Python modules.
- Type hints.
- Meaningful tests.
- Pagination.
- Database indexes.
- Configuration through environment variables.

Never fabricate test results or claim that a feature works without testing it.

============================================================
3. TECHNOLOGY STACK
============================================================

Use the following stack unless a compatibility issue makes a small substitution necessary.

Language:
- Python 3.12.

Backend:
- FastAPI.
- Pydantic v2.
- SQLAlchemy 2.x.
- Alembic.
- Psycopg 3.
- HTTPX.

Frontend:
- Streamlit.
- Plotly.

Data processing:
- Pandas.
- NumPy.
- Python standard library.

Database:
- PostgreSQL for DataPulse metadata and application state.
- PostgreSQL as the initial supported source database.

Security:
- Cryptography/Fernet for encrypting stored connection credentials.
- Environment-based secrets.
- Read-only access to monitored source databases.

Testing:
- Pytest.
- Pytest-cov.
- Ruff.
- Integration tests against PostgreSQL.

Infrastructure:
- Docker.
- Docker Compose.
- GitHub Actions for CI.

Keep dependency versions compatible. Pin sensible versions in the dependency files and avoid installing unnecessary packages.

============================================================
4. SYSTEM ARCHITECTURE
============================================================

Implement four main components.

A. FastAPI backend

Responsible for:
- Connection management.
- Dataset discovery.
- Monitoring configuration.
- Quality rule configuration.
- Manual scans.
- Historical scan queries.
- Alerts.
- Lineage.
- Reports.
- Dashboard API.

B. Background worker

Responsible for:
- Scheduled monitoring.
- Executing pending scans.
- Processing monitoring jobs.
- Updating run statuses.
- Recovering interrupted jobs.
- Generating alerts.
- Updating historical profiles.

Use a simple persistent, database-backed scheduling mechanism.

Scheduled tasks must not exist only in in-memory Python variables. Scheduling information and scan execution records must survive an application restart.

Use PostgreSQL transactions and row locking where necessary. In particular, use SELECT ... FOR UPDATE SKIP LOCKED when claiming eligible jobs so that concurrent workers cannot execute the same job.

The initial deployment can run one worker process. Nevertheless, design job claiming so that duplicate execution is prevented if another worker is later introduced.

C. Streamlit dashboard

Responsible for:
- Presenting the user interface.
- Calling the FastAPI backend.
- Displaying monitoring results.
- Configuring datasets and checks.
- Presenting trends, alerts, and lineage.
- Downloading reports.

The dashboard must communicate with the backend through its HTTP API. Do not duplicate database business logic in the dashboard.

D. PostgreSQL metadata database

Store:
- Source connection metadata.
- Encrypted connection credentials.
- Discovered datasets.
- Schema snapshots.
- Monitoring schedules.
- Quality rule definitions.
- Scan runs.
- Check results.
- Historical data profiles.
- Anomaly records.
- Alerts.
- Lineage relationships.
- Audit events.

Keep source database data and DataPulse metadata logically separate.

============================================================
5. REPOSITORY INSPECTION BEFORE DEVELOPMENT
============================================================

Before modifying anything:

1. Inspect the repository structure.
2. Check the current Git branch.
3. Check Git status.
4. Check whether the repository already contains code.
5. Inspect existing files and preserve useful work.
6. Check available Python, Docker, and PostgreSQL tooling.
7. Identify any existing tests or configuration.

IMPORTANT:
- Do not assume the default branch is named main.
- Do not assume a Git repository has an initial commit.
- Do not overwrite existing user work.
- Do not delete unrelated files.
- Do not force-push.
- Do not create unnecessary duplicate folders.
- Do not blindly replace the existing project configuration.

If the repository is completely empty, initialize the project correctly and create the required initial files.

Create a PROJECT_PLAN.md containing:
- Product scope.
- Architecture.
- Development milestones.
- Feature checklist.
- Testing checklist.
- Known limitations.

Keep the project plan updated throughout implementation.

============================================================
6. POSTGRESQL CONNECTION MANAGEMENT
============================================================

Users must be able to register PostgreSQL databases.

Implement:

1. Add connection.
2. Update connection metadata.
3. Delete connection.
4. Test connection.
5. Discover schemas.
6. Discover tables and views.
7. Select datasets to monitor.
8. Refresh dataset metadata.
9. View connection status.
10. Handle failed connections.

Connection fields:
- Connection name.
- Host.
- Port.
- Database.
- Username.
- Password.
- SSL mode.
- Optional connection description.

Security requirements:

- Encrypt stored database passwords.
- Use an environment-provided encryption key.
- Provide a command or utility to generate the encryption key.
- Never return decrypted passwords in API responses.
- Never print passwords or complete connection strings in logs.
- Never commit secrets.
- Provide a .env.example file.
- Mask sensitive information in the UI.

Use read-only transactions when querying source databases.

Document how a user can create a PostgreSQL account with SELECT-only permissions.

Where possible, enforce read-only transaction mode in the source connector as an additional safety measure.

Use SQLAlchemy inspection and safely quoted identifiers for schema and table discovery.

Never concatenate untrusted table or column names into SQL queries without validating and quoting identifiers.

Use parameterized queries for all user-supplied values.

Set reasonable statement timeouts for source queries.

DataPulse must never modify a real registered source database during monitoring.

============================================================
7. DATASET DISCOVERY AND MANAGEMENT
============================================================

After adding a connection, the user should be able to discover available:
- Schemas.
- Tables.
- Views.
- Columns.
- Column types.
- Nullable properties.
- Primary keys.
- Available indexes where practical.

Create a dataset page displaying:

- Dataset name.
- Source connection.
- Schema name.
- Table name.
- Dataset type.
- Approximate or exact row count.
- Number of columns.
- Last scan time.
- Last successful scan.
- Health status.
- Number of active alerts.
- Monitoring status.

Dataset controls:
- Enable or disable monitoring.
- Select the monitoring interval.
- Choose checks.
- Configure thresholds.
- Trigger a manual scan.
- View historical results.
- View schema history.
- View downstream dependencies.

Support:
- Monitoring individual tables.
- Monitoring multiple tables.
- Refreshing discovered metadata.

Handle deleted or inaccessible tables gracefully.

Do not assume every table has a primary key.

============================================================
8. DATA PROFILING ENGINE
============================================================

Build a reusable profiling engine.

It must collect meaningful statistics about monitored tables.

For each dataset, calculate:

General statistics:
- Row count.
- Column count.
- Number of rows added or removed since the previous scan.
- Approximate or exact count indicator.
- Last successful scan timestamp.

Column statistics:
- Data type.
- Null count.
- Non-null count.
- Null percentage.
- Distinct count where practical.
- Minimum for supported numeric/date types.
- Maximum for supported numeric/date types.
- Mean for numeric columns.
- Standard deviation for numeric columns.
- Median and selected quantiles when practical.

For categorical columns:
- Frequency distribution.
- Most frequent categories.
- Number of distinct values.
- Changes in category frequencies.

Performance requirements:

- Do not load an entire large source table into Python memory.
- Prefer SQL aggregate queries.
- Use bounded sampling only where necessary.
- Configure maximum profiling rows and query timeouts.
- Avoid excessively expensive operations by default.
- Clearly label approximate results.

For large PostgreSQL tables, support an approximate row count using PostgreSQL catalog statistics where appropriate. Clearly distinguish an estimate from an exact COUNT(*).

Store profiling results as historical metadata.

Privacy requirements:
- Never copy entire source records into the metadata database.
- Do not store raw customer records.
- Do not log source values.
- Do not expose actual category values by default.
- Store stable hashes and frequencies for categorical distribution analysis where possible.
- Allow users to understand the results without exposing sensitive data.

============================================================
9. DATA QUALITY VALIDATION ENGINE
============================================================

This is one of the most important parts of the product.

Create an extensible validation engine with reusable rule implementations.

Every check should return a structured result containing:

- Check ID.
- Dataset ID.
- Check type.
- Status.
- Severity.
- Observed value.
- Expected value.
- Evaluation message.
- Execution duration.
- Timestamp.
- Additional safe metadata.

Possible statuses:
- PASSED.
- FAILED.
- WARNING.
- ERROR.
- SKIPPED.

Implement the following checks.

A. Completeness checks

1. NOT NULL:
   Verify that a selected column does not contain prohibited null values.

2. NULL PERCENTAGE:
   Configure the maximum permitted null percentage.

3. COMPLETENESS THRESHOLD:
   Verify that the percentage of present values meets a minimum threshold.

B. Uniqueness checks

4. UNIQUE:
   Verify uniqueness of one selected column.

5. COMPOSITE UNIQUE:
   Verify that a combination of columns is unique.

6. DUPLICATE RECORDS:
   Identify duplicated values or records using selected columns.

C. Validity checks

7. ACCEPTED VALUES:
   Verify that values belong to an allowed set.

8. NUMERIC RANGE:
   Verify minimum and maximum permitted values.

9. REGEX:
   Validate supported string formats using safe regular expressions.

10. REFERENTIAL INTEGRITY:
    Verify that selected values in one table exist in a referenced table.

D. Freshness checks

11. DATA FRESHNESS:
    Identify the latest timestamp in a configured timestamp column.

12. FRESHNESS THRESHOLD:
    Alert when the latest available data is older than the configured threshold.

Example:
If an orders table should receive data every hour but its latest order timestamp is eight hours old, raise a freshness failure.

E. Schema checks

13. EXPECTED SCHEMA:
    Compare actual schema against a configured expected schema.

14. COLUMN ADDED:
    Detect newly introduced columns.

15. COLUMN REMOVED:
    Detect removed columns.

16. DATA TYPE CHANGED:
    Detect incompatible column type changes.

17. NULLABILITY CHANGED:
    Detect changes to nullable properties.

Classify schema changes and make severity configurable.

F. Volume checks

18. ROW COUNT THRESHOLD:
    Check minimum and maximum row counts.

19. ROW COUNT CHANGE:
    Detect unexpected row-count increases or decreases.

20. VOLUME ANOMALY:
    Compare current volume with historical behavior.

G. Distribution checks

21. NUMERIC DISTRIBUTION DRIFT:
    Detect unusual changes in numeric column distributions.

22. CATEGORICAL DISTRIBUTION DRIFT:
    Detect changes in categorical value frequencies.

Do not implement these as fake random anomaly detectors.

Each rule must have a clear mathematical or logical implementation, configurable thresholds, unit tests, and understandable explanation.

Do not support arbitrary user-supplied SQL execution in the first release.

============================================================
10. ANOMALY DETECTION ENGINE
============================================================

Implement explainable, deterministic anomaly detection.

Avoid unnecessary machine-learning models.

A. Row-count anomaly detection

Build a historical baseline using previous successful scans.

Use:
- Historical median.
- Median absolute deviation (MAD).
- Relative percentage change.
- Configurable minimum baseline observations.
- Configurable percentage thresholds.

Example:

Normal historical daily row count:
10,000
10,200
9,950
10,100
10,050

Current row count:
700

DataPulse should detect this as a potential volume anomaly.

The alert should explain:
- Current count.
- Historical baseline.
- Absolute difference.
- Percentage difference.
- Severity.
- Why the observation was considered anomalous.

Do not claim that a historical anomaly can be detected reliably when insufficient baseline data exists.

When there are fewer than the configured minimum successful observations, display a learning/baseline-building status.

Handle a zero MAD correctly. Use a documented fallback threshold rather than dividing by zero.

B. Numeric distribution drift

Compare current numeric profiles against a historical baseline.

Implement a comprehensible method using:
- Historical numeric statistics.
- Configurable distribution bins.
- Histogram comparison.
- Population Stability Index (PSI), where appropriate.

Document the formula and thresholds.

C. Categorical distribution drift

Compare category frequencies between the current scan and baseline.

Use a stable hash of category labels so raw values need not be retained.

Account for categories that disappear or newly appear.

Use smoothing to avoid division by zero.

Make drift thresholds configurable.

Every anomaly detector must have unit tests covering:
- Normal observations.
- Significant changes.
- Zero-valued baselines.
- Missing values.
- Insufficient history.
- Empty tables.
- Constant distributions.
- Numerical edge cases.

============================================================
11. HISTORICAL BASELINES
============================================================

Store historical profiles for each monitored dataset.

Users should be able to view:

- Row count over time.
- Null percentage over time.
- Duplicate count over time.
- Freshness over time.
- Numeric distribution changes.
- Categorical distribution changes.
- Quality score over time.
- Schema changes.

Implement selectable historical windows:
- Last 24 hours.
- Last 7 days.
- Last 30 days.
- Last 90 days.

When insufficient historical data exists, clearly explain this to the user.

Do not invent historical data to make charts look populated.

============================================================
12. SCHEDULING AND SCAN EXECUTION
============================================================

Users must be able to schedule scans.

Supported initial intervals:
- Every 5 minutes.
- Every 15 minutes.
- Every 30 minutes.
- Every hour.
- Every 6 hours.
- Every 24 hours.

Build:
- Persistent monitoring schedules.
- Durable scan-run records.
- Job claiming.
- Job execution.
- Job status updates.
- Retry handling.
- Interrupted-job recovery.
- Duplicate-job protection.

Persist scan states such as:
- QUEUED.
- RUNNING.
- COMPLETED.
- FAILED.
- INTERRUPTED.

The worker should:
1. Find due schedules.
2. Claim eligible work safely.
3. Create or claim scan runs.
4. Execute profiling.
5. Execute configured checks.
6. Store results.
7. Generate or update alerts.
8. Complete the scan.
9. Update the next scheduled time.

Handle the worker restarting during a scan.

Prevent two workers from processing the same scan simultaneously.

Use bounded retries. Avoid endless retries.

For manual scans, return a real run identifier and expose progress through the API.

============================================================
13. ALERT MANAGEMENT
============================================================

Create a functional alert-management system.

Alerts should be generated for:
- Freshness violations.
- Null threshold violations.
- Duplicate records.
- Schema changes.
- Volume anomalies.
- Distribution drift.
- Failed validation rules.
- Failed monitoring jobs.

Each alert must contain:
- Title.
- Description.
- Dataset.
- Check type.
- Severity.
- Observed value.
- Expected value.
- Created timestamp.
- Current status.
- Related scan.
- Affected downstream datasets where known.

Severity levels:
- INFO.
- WARNING.
- CRITICAL.

Alert lifecycle:
- OPEN.
- ACKNOWLEDGED.
- RESOLVED.

Requirements:
- Alert list.
- Alert details.
- Acknowledge alert.
- Resolve alert.
- Alert history.
- Alert filtering.
- Severity filtering.
- Dataset filtering.
- Time filtering.

Implement deduplication.

Do not create a new active alert on every scan for the same continuing failure.

When a previously failing condition becomes healthy, automatically resolve its active alert and preserve its history.

Implement a notification abstraction.

Include:
- In-app alerts.
- Optional email notification through SMTP environment variables.

Email configuration must be optional.

Do not make successful monitoring dependent on email being configured.

============================================================
14. DATA LINEAGE
============================================================

Build a dataset-level lineage system.

Users should be able to create relationships such as:

raw_orders
    |
    v
cleaned_orders
    |
    v
daily_sales
    |
    v
revenue_dashboard

Implement:
- Dataset nodes.
- Directed dependency edges.
- Upstream dependencies.
- Downstream dependencies.
- Lineage graph visualization.
- Dataset impact summary.
- Manual lineage relationship creation and editing.

Where practical, implement best-effort discovery of simple PostgreSQL view dependencies.

Never label inferred lineage as complete or authoritative.

Show whether a relationship is:
- Manually configured.
- Automatically inferred.

When a dataset has a failure, display its known downstream dependencies.

Example:

If raw_orders has a schema change, display:
- cleaned_orders may be affected.
- daily_sales may be affected.
- revenue_dashboard may be affected.

Explain that lineage is only as complete as the relationships registered or discovered by DataPulse. Do not claim to inspect every external ETL transformation automatically.

Design the lineage data model so that future OpenLineage event ingestion can be added without redesigning everything.

Column-level lineage is not mandatory in the first release.

============================================================
15. DATA QUALITY SCORE
============================================================

Implement an understandable quality score.

Use a transparent initial formula:

Quality Score =
100 * passed_checks / (passed_checks + failed_checks)

Do not include skipped or errored checks in the denominator. Show their counts separately.

If there are no applicable checks, display "Not enough data" rather than inventing a score.

Show:
- Overall score.
- Passed checks.
- Failed checks.
- Warnings.
- Errors.
- Skipped checks.
- Score history.
- Individual dataset scores.

Clearly document the formula.

The dashboard must never present the score as an objectively universal measure of data quality.

============================================================
16. DEMONSTRATION ENVIRONMENT
============================================================

This project must be easy to demonstrate during an interview.

Create a realistic synthetic e-commerce dataset.

Include PostgreSQL tables such as:
- customers.
- orders.
- order_items.
- products.
- payments.
- daily_sales.

Seed them with realistic synthetic data.

Include appropriate:
- Primary keys.
- Foreign keys.
- Timestamps.
- Numeric columns.
- Categorical columns.
- Nullable fields.

Generate enough rows to demonstrate meaningful profiling and monitoring without making the demo excessively slow.

Include a Failure Simulation Lab.

Users should be able to simulate these scenarios:

1. Normal operation.
2. Missing records.
3. Sudden row-count drop.
4. Duplicate orders.
5. Null-value spike.
6. Invalid numeric values.
7. Schema change.
8. Stale data.
9. Unexpected distribution shift.

Each scenario should:
- Explain what will happen.
- Apply the defect to the demonstration database.
- Allow the user to trigger a scan.
- Display the resulting check and alert.
- Explain why the issue was detected.

Provide a reset-to-clean-data option.

CRITICAL SAFETY REQUIREMENT:

The failure simulator must only write to the bundled demonstration database.

It must not obtain write access to real registered source databases.

Use an explicit demo-mode configuration and a separate privileged demo connection for simulation.

Verify that the demo-mode protection works.

============================================================
17. STREAMLIT DASHBOARD AND USER EXPERIENCE
============================================================

Build a polished, professional dashboard.

Use Plotly for charts.

The UI should feel like an actual developer/data-engineering product, not a basic classroom project.

Use:
- Consistent typography.
- Clean spacing.
- Clear navigation.
- Professional colors.
- Status indicators.
- Useful tables.
- Meaningful charts.
- Helpful empty states.
- Loading indicators.
- Error messages.
- Filters.
- Search.
- Download buttons.

Create these pages.

PAGE 1: OVERVIEW

Display:
- Total registered connections.
- Total monitored datasets.
- Healthy datasets.
- Datasets with warnings.
- Datasets with critical failures.
- Open alerts.
- Latest scan status.
- Overall quality score.
- Recent incidents.
- Recent scan activity.

Charts:
- Quality score trend.
- Row-count trend.
- Scan success/failure trend.
- Alerts by severity.
- Dataset health distribution.

PAGE 2: CONNECTIONS

Display registered PostgreSQL connections.

Actions:
- Add connection.
- Test connection.
- Edit connection.
- Remove connection.
- Discover datasets.
- Show connection status.

PAGE 3: DATASETS

Show:
- Dataset inventory.
- Schema.
- Table information.
- Column profiles.
- Monitoring configuration.
- Dataset health.
- Last scan.
- Data quality score.

PAGE 4: QUALITY CHECKS

Allow users to:
- Add rules.
- Edit rules.
- Delete rules.
- Enable or disable rules.
- Configure thresholds.
- Execute checks.
- View detailed outcomes.

PAGE 5: ANOMALIES

Display:
- Detected anomalies.
- Historical baseline.
- Observed value.
- Severity.
- Explanation.
- Related scan.
- Historical pattern.

PAGE 6: ALERTS

Functional alert lifecycle and filters.

PAGE 7: SCAN HISTORY

Display:
- Previous scans.
- Scan status.
- Start and end times.
- Duration.
- Checks executed.
- Passed checks.
- Failed checks.
- Errors.
- Detailed results.

PAGE 8: DATA LINEAGE

Provide an interactive graph using Plotly.

Show upstream and downstream datasets.

Allow users to inspect dependencies and impact.

PAGE 9: FAILURE SIMULATION LAB

Provide the demonstration scenarios described earlier.

PAGE 10: REPORTS

Generate downloadable:
- CSV reports.
- JSON reports.
- Dataset profile reports.
- Validation reports.
- Alert reports.

Every page must use actual backend data.

Do not hardcode chart values or create nonfunctional UI controls.

============================================================
18. REST API
============================================================

Design a documented FastAPI REST API.

At minimum, implement logically grouped endpoints for:

Health:
- GET /health
- GET /ready

Connections:
- GET /api/connections
- POST /api/connections
- GET /api/connections/{id}
- PATCH /api/connections/{id}
- DELETE /api/connections/{id}
- POST /api/connections/{id}/test
- POST /api/connections/{id}/discover

Datasets:
- GET /api/datasets
- GET /api/datasets/{id}
- POST /api/datasets/{id}/monitor
- PATCH /api/datasets/{id}/monitor
- POST /api/datasets/{id}/scan
- GET /api/datasets/{id}/profile
- GET /api/datasets/{id}/history

Checks:
- GET /api/checks
- POST /api/checks
- PATCH /api/checks/{id}
- DELETE /api/checks/{id}
- POST /api/checks/{id}/execute

Scans:
- GET /api/scans
- GET /api/scans/{id}
- GET /api/scans/{id}/results

Alerts:
- GET /api/alerts
- GET /api/alerts/{id}
- POST /api/alerts/{id}/acknowledge
- POST /api/alerts/{id}/resolve

Lineage:
- GET /api/lineage
- POST /api/lineage/edges
- DELETE /api/lineage/edges/{id}

Reports:
- GET /api/reports/quality
- GET /api/reports/alerts
- GET /api/reports/datasets/{id}

Demo:
- GET /api/demo/scenarios
- POST /api/demo/scenarios/{scenario}/run
- POST /api/demo/reset

These are the desired API capabilities; adjust route naming where needed to keep the interface consistent.

Requirements:
- Pydantic request and response models.
- Proper HTTP status codes.
- Pagination.
- Filtering.
- Input validation.
- Consistent error responses.
- OpenAPI documentation.
- Authentication for non-health administrative endpoints using a configurable API key.

Never expose database credentials in API responses.

============================================================
19. DATABASE DESIGN
============================================================

Design SQLAlchemy models and Alembic migrations.

At minimum, consider:

- SourceConnection.
- Dataset.
- DatasetColumn.
- MonitorSchedule.
- CheckDefinition.
- ScanRun.
- CheckResult.
- SchemaSnapshot.
- ColumnProfile.
- DatasetProfile.
- Anomaly.
- Alert.
- LineageEdge.
- AuditEvent.

Use appropriate:
- Foreign keys.
- Unique constraints.
- Indexes.
- Timestamps.
- Enum or constrained status values.
- Relationships.
- Cascading behavior where appropriate.

Avoid duplicating information unnecessarily.

Add indexes for frequently queried columns such as:
- Dataset ID.
- Connection ID.
- Scan timestamp.
- Scan status.
- Alert status.
- Severity.
- Scheduled execution time.

Use Alembic for all schema changes.

Do not rely on create_all() as the production migration strategy.

Provide a reproducible database initialization procedure.

============================================================
20. PROJECT STRUCTURE
============================================================

Use a modular layout similar to:

datapulse/
    app/
        main.py

        api/
            routes/
            dependencies/
            middleware/
            schemas/

        core/
            config.py
            security.py
            logging.py
            exceptions.py

        database/
            models/
            session.py
            migrations/

        connectors/
            base.py
            postgres.py
            discovery.py

        profiling/
            profiler.py
            statistics.py
            distributions.py

        quality/
            engine.py
            rules/
            results.py

        anomaly/
            baseline.py
            volume.py
            drift.py

        scheduler/
            worker.py
            jobs.py
            recovery.py

        alerts/
            service.py
            notifications.py

        lineage/
            service.py
            graph.py

        reports/
            export.py

        services/

    dashboard/
        app.py
        pages/
        components/
        api_client.py

    scripts/
        seed_demo.py
        generate_synthetic_data.py
        reset_demo.py

    tests/
        unit/
        integration/
        api/
        dashboard/

    docker/
        postgres/
        source_db/

    docs/
        architecture.md
        algorithms.md
        database_schema.md
        api_guide.md
        demo_guide.md
        deployment.md
        limitations.md

    .github/
        workflows/

    Dockerfile
    docker-compose.yml
    docker-compose.test.yml
    pyproject.toml
    requirements.txt
    alembic.ini
    .env.example
    .gitignore
    README.md
    INTERVIEW_GUIDE.md
    PROJECT_PLAN.md
    CHANGELOG.md
    LICENSE

You may modify this structure when there is a clear engineering reason.

Do not create empty modules just to match this example.

============================================================
21. TESTING REQUIREMENTS
============================================================

Testing is mandatory.

Create meaningful automated tests.

A. Unit tests

Test:
- Every quality rule.
- Null percentage calculation.
- Duplicate detection.
- Uniqueness checks.
- Freshness calculation.
- Schema comparison.
- Row-count anomaly algorithm.
- MAD calculations.
- Numeric distribution drift.
- Categorical distribution drift.
- PSI calculations.
- Quality score.
- Alert deduplication.
- Alert resolution.
- Connection credential encryption.
- Invalid input handling.
- Error conditions.

B. Integration tests

Use an actual PostgreSQL service for integration testing.

Test:
- Connecting to PostgreSQL.
- Discovering tables.
- Discovering columns.
- Profiling actual tables.
- Running validation rules.
- Running manual scans.
- Persisting scan history.
- Detecting schema changes.
- Detecting data anomalies.
- Creating and resolving alerts.
- Scheduling a monitoring job.
- Claiming a scheduled job safely.
- Recovering interrupted scans.
- Retrieving lineage.
- Exporting reports.

C. API tests

Test:
- Valid requests.
- Invalid requests.
- Missing fields.
- Unauthorized requests.
- Missing resources.
- Database failures.
- Correct status codes.
- Response schemas.

D. Security tests

Verify:
- Passwords are never exposed.
- Credentials are never logged.
- Read-only source access is enforced.
- User-supplied identifiers are safely validated.
- Demo mutation operations cannot target real registered databases.
- API-key protection works.

E. Dashboard verification

Verify that:
- Dashboard pages import successfully.
- API integration works.
- Empty states render correctly.
- Filters work.
- Tables display real backend data.
- Charts use real result history.
- Download operations produce valid files.
- Actions make actual API requests.

Use mocks only where appropriate for isolated unit tests. Do not replace all integration testing with mocks.

============================================================
22. THREE-ROUND VERIFICATION PROCESS
============================================================

After implementation, perform three distinct verification rounds.

ROUND 1: STATIC AND UNIT VERIFICATION

Run:
- Ruff.
- Type or static checks where configured.
- Unit tests.
- Coverage report.

Identify defects.

Fix them.

Re-run failing tests.

ROUND 2: INTEGRATION VERIFICATION

Start the required PostgreSQL test environment.

Run:
- Database migrations.
- Connection integration tests.
- Discovery tests.
- Profiling tests.
- Validation tests.
- Anomaly tests.
- Alert tests.
- Scheduling tests.
- API integration tests.

Fix failures.

Re-run all affected tests and the complete suite.

ROUND 3: FULL APPLICATION AND DEMO VERIFICATION

Start the complete application using Docker Compose.

Check:
- Metadata database health.
- Source database health.
- API readiness.
- Worker startup.
- Dashboard startup.
- Migrations.
- Demo data generation.
- Demo PostgreSQL connection.
- Dataset discovery.
- Profiling.
- Manual scan.
- Scheduled scan.
- Data-quality failure detection.
- Anomaly creation.
- Alert creation.
- Alert acknowledgement.
- Alert resolution.
- Lineage rendering.
- Report generation.
- Demo reset.

Execute at least these end-to-end scenarios:

Scenario A:
Clean orders table → scan → expected checks pass.

Scenario B:
Inject missing orders → scan → volume anomaly is detected.

Scenario C:
Introduce null values → scan → null check fails.

Scenario D:
Introduce duplicate orders → scan → uniqueness check fails.

Scenario E:
Introduce a schema change → scan → schema change is detected.

Scenario F:
Create an old timestamp → scan → freshness alert is generated.

Scenario G:
Change a numeric distribution → scan → drift detector identifies the unusual shift, provided sufficient baseline data exists.

After each scenario, check the actual saved results in the metadata database and verify the dashboard can retrieve them.

Fix all discovered defects.

Do not weaken tests, remove failing scenarios, or change expected results merely to make the test suite pass.

Run all relevant tests again after modifications.

If Docker, browser access, PostgreSQL, or another required capability is unavailable in your execution environment, do not pretend the test was completed. Run every possible alternative and record the exact blocker and remaining verification steps.

============================================================
23. DOCUMENTATION REQUIREMENTS
============================================================

Documentation is a major deliverable, not an afterthought.

README.md must include:

1. Project introduction.
2. Problem statement.
3. Product features.
4. Screenshots or clearly identified screenshot placeholders.
5. Architecture overview.
6. Technology stack.
7. Repository structure.
8. Installation instructions.
9. Docker Compose setup.
10. Environment configuration.
11. Database migrations.
12. Demo data setup.
13. Running the backend.
14. Running the dashboard.
15. Running the worker.
16. Registering a PostgreSQL connection.
17. Creating validation checks.
18. Scheduling scans.
19. Understanding anomaly results.
20. Understanding alerts.
21. Understanding lineage.
22. Exporting reports.
23. Running tests.
24. Troubleshooting.
25. Security considerations.
26. Known limitations.
27. Future roadmap.

ARCHITECTURE.md must explain:
- Component responsibilities.
- API-to-dashboard communication.
- Worker execution flow.
- Database design.
- Source connector.
- Profiling engine.
- Rule engine.
- Alert lifecycle.
- Scheduling.
- Failure recovery.
- Lineage.

ALGORITHMS.md must explain actual algorithms with formulas and worked examples.

Include:
- Null percentage.
- Duplicate detection.
- Freshness.
- Row-count deviation.
- Median.
- MAD.
- Distribution drift.
- PSI.
- Quality score.
- Alert deduplication.

INTERVIEW_GUIDE.md is especially important.

Write it as a learning document for the developer who must personally explain and defend the project.

Include:

A. Product understanding
- What problem does DataPulse solve?
- Why is data observability necessary?
- How does DataPulse work end to end?
- Why are the chosen components needed?

B. Architecture
- Explain every component.
- Explain every important module.
- Explain source connections versus metadata storage.
- Explain the API-to-dashboard workflow.
- Explain the worker lifecycle.
- Explain how scan results are persisted.

C. Algorithms
- Explain each algorithm in simple language.
- Give formulas.
- Work through numerical examples.
- Explain edge cases.
- Explain when the method can produce false positives.

D. Backend concepts
- FastAPI.
- REST APIs.
- SQLAlchemy.
- Pydantic.
- Transactions.
- Database migrations.
- Connection pooling.
- PostgreSQL read-only transactions.
- Row locks.
- Job scheduling.
- Persistent task execution.
- Retry and recovery.

E. Data engineering concepts
- Data profiling.
- Data quality.
- Schema evolution.
- Freshness.
- Distribution drift.
- Pipeline monitoring.
- Data lineage.
- Baselines.
- Historical observability.

F. Interview questions

Prepare at least:
- 30 basic questions.
- 30 intermediate questions.
- 20 advanced questions.

Include good answers.

Questions should cover both DataPulse-specific implementation and general backend/data-engineering concepts.

G. Code walkthrough
Identify important files and explain:
- What each file does.
- Important classes.
- Important functions.
- Important algorithms.
- How the components interact.

H. Trade-offs
Explain:
- Why PostgreSQL is used.
- Why FastAPI is used.
- Why Streamlit is used.
- Why the system uses scheduled profiling in v1 instead of CDC.
- Limitations of polling.
- Exact versus estimated row counts.
- Risks of scanning large datasets.
- Limitations of manually declared lineage.
- How the architecture could scale.

I. Honest limitations
List what the application does not support yet and what would be needed to add it.

The interview guide must reflect the actual implementation. Never describe an unimplemented feature as completed.

============================================================
24. DEPLOYMENT AND REPRODUCIBILITY
============================================================

Provide:
- Dockerfiles.
- Docker Compose configuration.
- Health checks.
- Environment configuration.
- Database initialization.
- Alembic migrations.
- Demo seed process.
- Persistent database volumes.
- Restart policies where appropriate.

A fresh user should be able to follow the README and start the application locally.

Provide commands for:
- Installation.
- Starting services.
- Stopping services.
- Applying migrations.
- Seeding demo data.
- Resetting demo data.
- Executing tests.
- Viewing application logs.

Create a GitHub Actions workflow that runs linting and tests using a PostgreSQL service.

Do not commit .env files, database dumps containing secrets, API keys, passwords, or generated credentials.

============================================================
25. PRODUCT QUALITY AND PERFORMANCE
============================================================

Pay attention to:
- Consistent API responses.
- Responsive dashboard layouts.
- Proper error messages.
- Database query efficiency.
- Avoiding N+1 queries.
- Pagination.
- Query timeouts.
- Bounded work queues.
- Efficient historical queries.
- Indexes.
- Connection management.
- Reusable code.
- Type hints.
- Logging and debugging.

Keep the first version suitable for small and medium demonstration databases.

Document performance limitations for very large tables.

Do not claim enterprise-scale throughput without benchmarks.

Include a basic benchmark script for profiling a dataset of different sizes if practical. Report actual measurements rather than fabricated performance figures.

============================================================
26. DEVELOPMENT MILESTONES
============================================================

Implement incrementally.

MILESTONE 1: Foundation
- Repository setup.
- Dependencies.
- Environment configuration.
- Database models.
- Alembic migrations.
- Docker Compose.
- Health endpoints.

MILESTONE 2: PostgreSQL connectivity
- Connection management.
- Credential encryption.
- Connection tests.
- Dataset discovery.
- Column discovery.

MILESTONE 3: Data profiling
- Table statistics.
- Column statistics.
- Historical snapshots.
- Performance safeguards.

MILESTONE 4: Quality engine
- Validation framework.
- Completeness rules.
- Uniqueness rules.
- Validity rules.
- Freshness rules.
- Schema checks.
- Volume checks.

MILESTONE 5: Anomaly detection
- Historical baselines.
- MAD-based detection.
- Numeric drift.
- Categorical drift.
- Anomaly explanations.

MILESTONE 6: Worker and scheduling
- Persistent schedules.
- Job execution.
- Scan history.
- Interrupted-job recovery.
- Duplicate execution prevention.

MILESTONE 7: Alerts
- Alert lifecycle.
- Deduplication.
- Automatic resolution.
- Optional email delivery.

MILESTONE 8: Lineage
- Lineage models.
- Manual relationships.
- Dependency graph.
- Downstream impact summaries.

MILESTONE 9: Dashboard
- Overview.
- Connections.
- Datasets.
- Checks.
- Anomalies.
- Alerts.
- Scan history.
- Lineage.
- Failure simulation.
- Reports.

MILESTONE 10: Demo and delivery
- Synthetic dataset.
- Failure simulation.
- Reset operation.
- Integration tests.
- End-to-end tests.
- Documentation.
- Final verification.

After each milestone:
1. Run relevant tests.
2. Fix discovered issues.
3. Update PROJECT_PLAN.md.
4. Ensure the application remains runnable.

Do not leave half-finished milestones and move on merely to create more files.

============================================================
27. ACCEPTANCE CRITERIA
============================================================

The project is considered complete only when these core workflows work.

WORKFLOW 1:
A user registers a PostgreSQL database, tests the connection, and discovers tables.

WORKFLOW 2:
A user selects an orders table and DataPulse calculates its profile.

WORKFLOW 3:
A user creates a NOT NULL, UNIQUE, or FRESHNESS rule and runs a scan.

WORKFLOW 4:
DataPulse saves the check results and exposes the historical scan.

WORKFLOW 5:
A user schedules monitoring and the background worker executes due scans.

WORKFLOW 6:
A table experiences a sudden record-count drop and DataPulse detects it against historical data.

WORKFLOW 7:
A data-quality failure generates an alert, which can be acknowledged and resolved.

WORKFLOW 8:
A user displays lineage and identifies downstream datasets that could be affected.

WORKFLOW 9:
A user runs a demonstration failure scenario, sees the real check fail, and resets the demo dataset.

WORKFLOW 10:
A user exports a genuine report containing stored scan results.

WORKFLOW 11:
All available tests pass, and the final verification report accurately explains what was and was not executed.

============================================================
28. IMPORTANT DEVELOPMENT BEHAVIOUR
============================================================

Follow these rules throughout development.

1. Do actual implementation, not just planning.

2. Do not stop after generating the folder structure.

3. Do not generate placeholder functions for major features.

4. Do not use hardcoded results to simulate working backend functionality.

5. Do not create charts with random data.

6. Do not skip the PostgreSQL integration.

7. Do not use an in-memory database as a replacement for persistent application storage.

8. Do not skip migrations.

9. Do not use unrestricted source-database write access.

10. Do not silently swallow exceptions.

11. Do not leave core TODO comments instead of implementing the feature.

12. Do not claim a test passed unless it actually ran.

13. Do not remove tests simply because an implementation fails.

14. Do not repeatedly rewrite functioning code without a concrete reason.

15. Do not introduce technologies outside the selected stack without explaining why they are necessary.

16. Prefer a smaller number of complete, tested features over a large number of unfinished features.

17. Use the best available tools in the coding environment to inspect, execute, debug, and verify the application.

18. If a tool or environment restriction prevents a task, explain the limitation and continue with all remaining work.

19. Keep a record of important design decisions and known limitations.

20. Use AI credits efficiently. Do not run redundant repository-wide rewrites or unnecessary repeated operations just to consume credits. Prioritize implementation, debugging, integration testing, and technical documentation.

============================================================
29. FINAL DELIVERY REPORT
============================================================

When implementation and verification are complete, produce a final report containing:

1. Project completion summary.
2. Implemented features.
3. Architecture.
4. Repository structure.
5. Important algorithms.
6. Database schema summary.
7. API endpoint summary.
8. Dashboard pages.
9. Demo scenario results.
10. Tests executed.
11. Test results.
12. Coverage report, if available.
13. Lint and static-check results.
14. Docker execution results.
15. Any failed tests and how they were fixed.
16. Any remaining limitations.
17. Exact local startup instructions.
18. Files created or modified.
19. Recommended next development steps.

Clearly distinguish:
- Implemented and verified.
- Implemented but not fully verified.
- Not implemented.

Do not exaggerate the completeness of the product.

============================================================
START NOW
============================================================

First inspect the actual repository and environment.

Then create PROJECT_PLAN.md and implement DataPulse milestone by milestone.

Do not respond with only a plan or ask me to implement individual components manually.

Create the actual files, run the application, execute the tests, fix defects, and complete the verification process to the greatest extent supported by the available environment.

The final deliverable must be a working and demonstrable DataPulse application with complete documentation and an interview guide.

