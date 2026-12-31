import pytest
from sqlalchemy import create_engine, select
from sqlalchemy.orm import Session

from datapulse.alerts.service import resolve_alert, upsert_alert
from datapulse.core.config import Settings
from datapulse.database.models import Alert, Dataset, SourceConnection
from datapulse.database.session import Base
from datapulse.demo import SCENARIOS, SCENARIO_SQL, apply_scenario
from datapulse.demo_safety import validate_demo_seed_target


def test_demo_seed_guard_accepts_only_explicit_bundled_target():
    validate_demo_seed_target(
        "postgresql://demo_admin:demo-admin-only@localhost:5433/shop", True, True
    )
    with pytest.raises(ValueError, match="DEMO_MODE"):
        validate_demo_seed_target(
            "postgresql://demo_admin:demo-admin-only@localhost:5433/shop", False, True
        )
    with pytest.raises(ValueError, match="confirmation"):
        validate_demo_seed_target(
            "postgresql://demo_admin:demo-admin-only@localhost:5433/shop", True, False
        )
    with pytest.raises(ValueError, match="bundled"):
        validate_demo_seed_target(
            "postgresql://somebody:secret@remote.example:5432/production", True, True
        )


def test_scenario_mutations_are_allowlisted_and_demo_mode_is_required(monkeypatch):
    assert set(SCENARIOS) == set(SCENARIO_SQL) | {"normal"}
    with pytest.raises(ValueError, match="Unknown scenario"):
        apply_scenario("DROP TABLE orders")
    monkeypatch.setattr(
        "datapulse.demo.get_settings",
        lambda: Settings(
            demo_database_url="postgresql://demo_admin:demo-admin-only@localhost:5433/shop",
            demo_mode=False,
        ),
    )
    with pytest.raises(ValueError, match="DEMO_MODE"):
        apply_scenario("normal")


def test_alerts_deduplicate_and_resolve(tmp_path):
    engine = create_engine(f"sqlite:///{tmp_path}/alerts.db")
    Base.metadata.create_all(engine)
    with Session(engine) as session:
        connection = SourceConnection(
            name="src",
            host="localhost",
            database="db",
            username="reader",
            encrypted_password="encrypted",
        )
        session.add(connection)
        session.flush()
        dataset = Dataset(connection_id=connection.id, schema_name="public", table_name="orders")
        session.add(dataset)
        session.flush()
        first = upsert_alert(session, dataset.id, "Failure", "detail", "WARNING", "check:NULL")
        duplicate = upsert_alert(
            session, dataset.id, "Failure updated", "new detail", "CRITICAL", "check:NULL"
        )
        assert first.id == duplicate.id
        assert session.query(Alert).count() == 1
        assert duplicate.description == "new detail"
        resolve_alert(session, duplicate)
        session.commit()
        assert session.scalar(select(Alert)).status == "RESOLVED"
    Base.metadata.drop_all(engine)
    engine.dispose()
