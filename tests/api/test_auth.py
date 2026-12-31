from fastapi.testclient import TestClient

from datapulse.api.main import app
from datapulse.core.config import get_settings


def test_health_is_public():
    response = TestClient(app).get("/health")
    assert response.status_code == 200
    assert response.json() == {"status": "ok"}


def test_admin_endpoint_requires_api_key():
    response = TestClient(app).get("/api/connections")
    assert response.status_code == 401


def test_admin_endpoint_rejects_wrong_key():
    response = TestClient(app).get("/api/connections", headers={"X-API-Key": "wrong"})
    assert response.status_code == 401


def test_demo_scenario_catalog_requires_admin_key():
    response = TestClient(app).get(
        "/api/demo/scenarios", headers={"X-API-Key": get_settings().api_key}
    )
    assert response.status_code == 200
    names = {scenario["id"] for scenario in response.json()["scenarios"]}
    assert {
        "normal",
        "missing_records",
        "duplicate_records",
        "null_spike",
        "invalid_numeric",
        "schema_change",
    } <= names
