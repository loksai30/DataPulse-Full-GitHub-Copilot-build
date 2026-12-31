import os
from urllib.parse import urlparse

import psycopg
import pytest
from fastapi.testclient import TestClient
from sqlalchemy import update

from datapulse.api.main import app
from datapulse.database.models import MonitorSchedule, now_utc
from datapulse.database.session import SessionLocal
from datapulse.scheduler.worker import run_once

API_KEY = os.getenv("API_KEY", "integration-key")
SOURCE_URL = os.getenv("TEST_SOURCE_DATABASE_URL")
ADMIN_URL = os.getenv("TEST_SOURCE_ADMIN_URL")
pytestmark = pytest.mark.skipif(
    not (SOURCE_URL and ADMIN_URL and os.getenv("DATABASE_URL")),
    reason="PostgreSQL API integration URLs are not configured",
)


def test_real_api_scan_alert_schedule_lineage_and_report():
    source = urlparse(SOURCE_URL)
    client = TestClient(app)
    headers = {"X-API-Key": API_KEY}
    connection_response = client.post(
        "/api/connections",
        headers=headers,
        json={
            "name": f"integration-{os.getpid()}",
            "host": source.hostname,
            "port": source.port,
            "database": source.path.lstrip("/"),
            "username": source.username,
            "password": source.password,
        },
    )
    assert connection_response.status_code == 201
    connection = connection_response.json()
    assert "password" not in connection and "encrypted_password" not in connection
    connection_id = connection["id"]
    admin_conn = psycopg.connect(ADMIN_URL)
    try:
        with admin_conn.cursor() as cursor:
            cursor.execute("DROP TABLE IF EXISTS public.datapulse_quality_probe")
            cursor.execute(
                "CREATE TABLE public.datapulse_quality_probe (probe_id integer, tag text)"
            )
            cursor.execute(
                "INSERT INTO public.datapulse_quality_probe VALUES (1, NULL), (1, 'duplicate')"
            )
        admin_conn.commit()
        assert (
            client.post(f"/api/connections/{connection_id}/test", headers=headers).json()["status"]
            == "CONNECTED"
        )
        assert (
            client.post(f"/api/connections/{connection_id}/discover", headers=headers).json()[
                "discovered"
            ]
            >= 2
        )
        datasets = client.get("/api/datasets", headers=headers).json()
        orders = next(
            d for d in datasets if d["connection_id"] == connection_id and d["table"] == "orders"
        )
        customers = next(
            d for d in datasets if d["connection_id"] == connection_id and d["table"] == "customers"
        )
        probe = next(
            d
            for d in datasets
            if d["connection_id"] == connection_id and d["table"] == "datapulse_quality_probe"
        )
        order_id, customer_id = orders["id"], customers["id"]
        for definition in [
            {"name": "required tag", "check_type": "NOT_NULL", "config": {"column": "tag"}},
            {"name": "unique probe id", "check_type": "UNIQUE", "config": {"column": "probe_id"}},
        ]:
            response = client.post(
                f"/api/checks?dataset_id={probe['id']}", headers=headers, json=definition
            )
            assert response.status_code == 201
        probe_run = client.post(f"/api/datasets/{probe['id']}/scan", headers=headers).json()
        probe_results = client.get(f"/api/scans/{probe_run['id']}/results", headers=headers).json()
        assert {result["status"] for result in probe_results} == {"FAILED"}
        assert (
            len(
                client.get(
                    "/api/alerts", headers=headers, params={"dataset_id": probe["id"]}
                ).json()
            )
            == 2
        )
        expected_schema = {column["name"]: column["type"] for column in probe["columns"]}
        schema_check = client.post(
            f"/api/checks?dataset_id={probe['id']}",
            headers=headers,
            json={
                "name": "expected probe schema",
                "check_type": "EXPECTED_SCHEMA",
                "config": {"columns": expected_schema},
            },
        )
        assert schema_check.status_code == 201
        schema_run = client.post(f"/api/datasets/{probe['id']}/scan", headers=headers).json()
        schema_results = client.get(
            f"/api/scans/{schema_run['id']}/results", headers=headers
        ).json()
        assert (
            next(x for x in schema_results if x["check_type"] == "EXPECTED_SCHEMA")["status"]
            == "PASSED"
        )
        with admin_conn.cursor() as cursor:
            cursor.execute(
                "ALTER TABLE public.datapulse_quality_probe ADD COLUMN simulation_added text"
            )
        admin_conn.commit()
        schema_run = client.post(f"/api/datasets/{probe['id']}/scan", headers=headers).json()
        schema_results = client.get(
            f"/api/scans/{schema_run['id']}/results", headers=headers
        ).json()
        assert (
            next(x for x in schema_results if x["check_type"] == "EXPECTED_SCHEMA")["status"]
            == "FAILED"
        )
        with admin_conn.cursor() as cursor:
            cursor.execute(
                "ALTER TABLE public.datapulse_quality_probe DROP COLUMN simulation_added"
            )
        admin_conn.commit()
        schema_run = client.post(f"/api/datasets/{probe['id']}/scan", headers=headers).json()
        schema_results = client.get(
            f"/api/scans/{schema_run['id']}/results", headers=headers
        ).json()
        assert (
            next(x for x in schema_results if x["check_type"] == "EXPECTED_SCHEMA")["status"]
            == "PASSED"
        )
        for definition in [
            {"name": "minimum rows", "check_type": "ROW_COUNT", "config": {"min": 1}},
            {"name": "unique order id", "check_type": "UNIQUE", "config": {"column": "id"}},
        ]:
            response = client.post(
                f"/api/checks?dataset_id={order_id}", headers=headers, json=definition
            )
            assert response.status_code == 201
        for _ in range(3):
            run = client.post(f"/api/datasets/{order_id}/scan", headers=headers).json()
            assert run["status"] == "COMPLETED"
            outcomes = client.get(f"/api/scans/{run['id']}/results", headers=headers).json()
            assert all(item["status"] == "PASSED" for item in outcomes)
        assert (
            client.get(f"/api/datasets/{order_id}/profile", headers=headers).json()["row_count"]
            == 1200
        )
        assert client.patch(
            f"/api/datasets/{order_id}/monitor",
            headers=headers,
            json={"enabled": True, "interval_minutes": 5},
        ).json()["monitored"]
        with SessionLocal.begin() as session:
            session.execute(
                update(MonitorSchedule)
                .where(MonitorSchedule.dataset_id == order_id)
                .values(next_run_at=now_utc())
            )
        assert run_once()
        assert client.get("/api/scans", headers=headers).json()

        with admin_conn.cursor() as cursor:
            cursor.execute("DELETE FROM public.orders WHERE id > 500")
        admin_conn.commit()
        anomaly_run = client.post(f"/api/datasets/{order_id}/scan", headers=headers).json()
        assert anomaly_run["status"] == "COMPLETED"
        anomaly_alerts = client.get(
            "/api/alerts", headers=headers, params={"dataset_id": order_id}
        ).json()
        assert any("row-count" in alert["title"] for alert in anomaly_alerts)
        alert = anomaly_alerts[0]
        assert (
            client.post(f"/api/alerts/{alert['id']}/acknowledge", headers=headers).json()["status"]
            == "ACKNOWLEDGED"
        )
        assert (
            client.post(f"/api/alerts/{alert['id']}/resolve", headers=headers).json()["status"]
            == "RESOLVED"
        )

        edge = client.post(
            "/api/lineage/edges",
            headers=headers,
            json={"upstream_id": customer_id, "downstream_id": order_id},
        )
        assert edge.status_code == 201
        assert len(client.get("/api/lineage", headers=headers).json()["edges"]) == 1
        report = client.get(
            "/api/reports/datasets/" + str(order_id) + "?format=csv", headers=headers
        )
        assert report.status_code == 200 and "row_count" in report.text
        assert (
            client.delete(f"/api/lineage/edges/{edge.json()['id']}", headers=headers).status_code
            == 204
        )
    finally:
        admin_conn.rollback()
        with admin_conn.cursor() as cursor:
            cursor.execute("DROP TABLE IF EXISTS public.datapulse_quality_probe")
            cursor.execute(
                """
                INSERT INTO public.orders (id, customer_id, amount, status, created_at)
                SELECT i, 1 + (i % 200), (25 + (i % 450))::numeric(10, 2),
                       (ARRAY['paid', 'shipped', 'pending', 'refunded'])[1 + (i % 4)],
                       now() - (i || ' minutes')::interval
                FROM generate_series(501, 1200) AS i
                ON CONFLICT (id) DO NOTHING
                """
            )
        admin_conn.commit()
        admin_conn.close()
        client.delete(f"/api/connections/{connection_id}", headers=headers)
