from pathlib import Path

import psycopg

from datapulse.core.config import get_settings
from datapulse.demo_safety import validate_demo_seed_target

SCENARIOS = {
    "normal": {
        "title": "Normal operation",
        "description": "Leave the bundled source unchanged and scan the selected datasets.",
    },
    "missing_records": {
        "title": "Missing records",
        "description": "Delete demo orders above ID 500 to create a substantial volume drop.",
    },
    "duplicate_records": {
        "title": "Duplicate records",
        "description": "Duplicate the demo probe email so a UNIQUE(email) rule fails.",
    },
    "null_spike": {
        "title": "Null-value spike",
        "description": "Make probe emails nullable and set them all to NULL.",
    },
    "invalid_numeric": {
        "title": "Invalid numeric values",
        "description": "Set probe amounts below zero for a configured numeric-range rule.",
    },
    "schema_change": {
        "title": "Schema change",
        "description": "Add a column to the probe table; compare to a prior expected schema.",
    },
}

SCENARIO_SQL = {
    "missing_records": ("DELETE FROM public.orders WHERE id > 500",),
    "duplicate_records": (
        """
        ALTER TABLE public.demo_quality_probe
            DROP CONSTRAINT IF EXISTS demo_quality_probe_email_key
        """,
        """
        UPDATE public.demo_quality_probe
            SET email = (SELECT email FROM public.demo_quality_probe WHERE id = 1)
            WHERE id = 2
        """,
    ),
    "null_spike": (
        "ALTER TABLE public.demo_quality_probe ALTER COLUMN email DROP NOT NULL",
        "UPDATE public.demo_quality_probe SET email = NULL",
    ),
    "invalid_numeric": ("UPDATE public.demo_quality_probe SET amount = -999",),
    "schema_change": (
        """
        ALTER TABLE public.demo_quality_probe
            ADD COLUMN IF NOT EXISTS simulation_added text
        """,
    ),
}


def _demo_url() -> str:
    settings = get_settings()
    validate_demo_seed_target(settings.demo_database_url, settings.demo_mode, True)
    return settings.demo_database_url


def apply_scenario(name: str) -> dict:
    if name not in SCENARIOS:
        raise ValueError(f"Unknown scenario: {name}")
    url = _demo_url()
    affected = 0
    if name != "normal":
        with psycopg.connect(url, autocommit=True) as connection:
            for statement in SCENARIO_SQL[name]:
                cursor = connection.execute(statement)
                affected = cursor.rowcount if cursor.rowcount >= 0 else affected
    return {
        "scenario": name,
        **SCENARIOS[name],
        "affected_rows": affected,
        "next_step": "Refresh discovery if schema changed, then run a manual scan.",
    }


def reset_demo() -> dict:
    url = _demo_url()
    seed_path = Path(__file__).resolve().parents[1] / "docker" / "source_db" / "001_demo.sql"
    seed_sql = seed_path.read_text(encoding="utf-8")
    with psycopg.connect(url, autocommit=True) as connection:
        connection.execute("DROP SCHEMA public CASCADE")
        connection.execute("CREATE SCHEMA public")
        connection.execute(seed_sql)
    return {"status": "reset", "message": "Bundled demo tables were rebuilt from clean seed data."}
