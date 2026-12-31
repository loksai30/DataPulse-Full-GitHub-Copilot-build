# Deployment

Docker Compose starts metadata PostgreSQL, a separate synthetic source
PostgreSQL, a one-shot Alembic migration service, API, worker and Streamlit
dashboard. Database volumes persist across restarts. The API and worker wait
for schema migrations before starting. Configure API and encryption secrets in
a local `.env`, not in source control. The bundled demo database credentials
are intentionally for local demonstrations only.

The seeded source runs as a separate admin bootstrap account and a
`demo_ro` role granted only SELECT. Monitoring uses the read-only role. The
optional reset script requires both `DEMO_MODE=true` and
`ALLOW_DEMO_SEED=1`, and accepts only the bundled `shop` target and admin
bootstrap role.

For an external source, create a dedicated PostgreSQL login with `CONNECT`,
`USAGE` on the intended schema and `SELECT` on intended tables. Avoid granting
write, ownership or superuser privileges. Set suitable source network
firewalling and tune `profile_timeout_ms` for your environment. Back up
metadata and the encryption key together.
