"""Rebuild the bundled demonstration source database (never a registered source)."""

import os
from pathlib import Path

import psycopg

from datapulse.demo_safety import validate_demo_seed_target

demo_url = os.environ.get(
    "DEMO_DATABASE_URL", "postgresql://demo_admin:demo-admin-only@localhost:5433/shop"
)
try:
    validate_demo_seed_target(
        demo_url,
        os.environ.get("DEMO_MODE", "false").lower() == "true",
        os.environ.get("ALLOW_DEMO_SEED") == "1",
    )
except ValueError as exc:
    raise SystemExit(f"Refusing to seed: {exc}") from exc
with psycopg.connect(demo_url, autocommit=True) as conn:
    conn.execute("DROP SCHEMA public CASCADE")
    conn.execute("CREATE SCHEMA public")
    conn.execute(Path("docker/source_db/001_demo.sql").read_text())
print("Bundled demo tables have been rebuilt.")
