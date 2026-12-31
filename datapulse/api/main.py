import csv
import io
import logging
import secrets
from datetime import timedelta
from typing import Any

from fastapi import Depends, FastAPI, Header, HTTPException, Query, Response
from pydantic import BaseModel, Field
from sqlalchemy import select
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session, joinedload

from datapulse.connectors.postgres import discover, test_source
from datapulse.core.config import get_settings
from datapulse.core.security import CredentialCipher
from datapulse.demo import SCENARIOS, apply_scenario, reset_demo
from datapulse.database.models import (
    Alert,
    CheckDefinition,
    CheckResult,
    Dataset,
    DatasetProfile,
    LineageEdge,
    MonitorSchedule,
    ScanRun,
    SourceConnection,
    now_utc,
)
from datapulse.database.session import SessionLocal
from datapulse.quality.engine import SUPPORTED_CHECKS
from datapulse.services.scans import run_scan, scan_payload

app = FastAPI(
    title="DataPulse API", version="0.1.0", description="Data quality and observability API"
)
logging.basicConfig(
    level=get_settings().log_level,
    format="%(asctime)s %(levelname)s %(name)s %(message)s",
)
INTERVALS = {5, 15, 30, 60, 360, 1440}


def db_session():
    with SessionLocal() as session:
        yield session


def require_key(x_api_key: str | None = Header(default=None)) -> None:
    if x_api_key is None or not secrets.compare_digest(x_api_key, get_settings().api_key):
        raise HTTPException(status_code=401, detail="A valid X-API-Key header is required")


admin = [Depends(require_key)]


def cipher() -> CredentialCipher:
    try:
        return CredentialCipher(get_settings().encryption_key)
    except ValueError as exc:
        raise HTTPException(status_code=503, detail=str(exc)) from exc


class ConnectionCreate(BaseModel):
    name: str = Field(min_length=1, max_length=120)
    host: str = Field(min_length=1, max_length=255)
    port: int = Field(default=5432, ge=1, le=65535)
    database: str = Field(min_length=1, max_length=120)
    username: str = Field(min_length=1, max_length=120)
    password: str
    sslmode: str = "prefer"
    description: str = ""


class ConnectionResponse(BaseModel):
    id: int
    name: str
    host: str
    port: int
    database: str
    username: str
    sslmode: str
    description: str
    status: str
    last_tested_at: Any | None


class ConnectionPatch(BaseModel):
    name: str | None = Field(default=None, min_length=1, max_length=120)
    description: str | None = None
    password: str | None = None
    sslmode: str | None = None


class CheckCreate(BaseModel):
    name: str = Field(min_length=1, max_length=120)
    check_type: str
    config: dict[str, Any] = Field(default_factory=dict)
    enabled: bool = True


class CheckPatch(BaseModel):
    name: str | None = Field(default=None, min_length=1, max_length=120)
    check_type: str | None = None
    config: dict[str, Any] | None = None
    enabled: bool | None = None


class DatasetResponse(BaseModel):
    id: int
    connection_id: int
    connection: str
    schema_name: str = Field(alias="schema")
    table: str
    type: str
    monitored: bool
    columns: list[dict[str, Any]]


class ScanResponse(BaseModel):
    id: int
    dataset_id: int
    status: str
    started_at: Any | None
    completed_at: Any | None
    created_at: Any | None
    error: str | None


class AlertResponse(BaseModel):
    id: int
    dataset_id: int
    title: str
    description: str
    severity: str
    status: str
    created_at: Any
    resolved_at: Any | None


class MonitorPatch(BaseModel):
    enabled: bool
    interval_minutes: int = 60


class EdgeCreate(BaseModel):
    upstream_id: int
    downstream_id: int


def connection_public(item: SourceConnection) -> dict[str, Any]:
    return {
        "id": item.id,
        "name": item.name,
        "host": item.host,
        "port": item.port,
        "database": item.database,
        "username": item.username,
        "sslmode": item.sslmode,
        "description": item.description,
        "status": item.status,
        "last_tested_at": item.last_tested_at,
    }


@app.get("/health")
def health():
    return {"status": "ok"}


@app.get("/ready")
def ready(session: Session = Depends(db_session)):
    try:
        session.execute(select(1))
        return {"status": "ready"}
    except Exception as exc:
        raise HTTPException(status_code=503, detail="Metadata database unavailable") from exc


@app.get("/api/connections", dependencies=admin, response_model=list[ConnectionResponse])
def list_connections(session: Session = Depends(db_session)):
    return [
        connection_public(x)
        for x in session.scalars(select(SourceConnection).order_by(SourceConnection.id))
    ]


@app.post(
    "/api/connections", status_code=201, dependencies=admin, response_model=ConnectionResponse
)
def create_connection(
    body: ConnectionCreate,
    session: Session = Depends(db_session),
    secret: CredentialCipher = Depends(cipher),
):
    item = SourceConnection(
        **body.model_dump(exclude={"password"}), encrypted_password=secret.encrypt(body.password)
    )
    session.add(item)
    try:
        session.commit()
    except IntegrityError as exc:
        session.rollback()
        raise HTTPException(status_code=409, detail="Connection name already exists") from exc
    return connection_public(item)


@app.get("/api/connections/{connection_id}", dependencies=admin, response_model=ConnectionResponse)
def get_connection(connection_id: int, session: Session = Depends(db_session)):
    return connection_public(get_or_404(session, SourceConnection, connection_id))


@app.patch(
    "/api/connections/{connection_id}", dependencies=admin, response_model=ConnectionResponse
)
def update_connection(
    connection_id: int,
    body: ConnectionPatch,
    session: Session = Depends(db_session),
    secret: CredentialCipher = Depends(cipher),
):
    item = get_or_404(session, SourceConnection, connection_id)
    values = body.model_dump(exclude_unset=True)
    if "password" in values:
        item.encrypted_password = secret.encrypt(values.pop("password"))
    for key, value in values.items():
        setattr(item, key, value)
    session.commit()
    return connection_public(item)


@app.delete("/api/connections/{connection_id}", status_code=204, dependencies=admin)
def delete_connection(connection_id: int, session: Session = Depends(db_session)):
    session.delete(get_or_404(session, SourceConnection, connection_id))
    session.commit()
    return Response(status_code=204)


@app.post("/api/connections/{connection_id}/test", dependencies=admin)
def connection_test(
    connection_id: int,
    session: Session = Depends(db_session),
    secret: CredentialCipher = Depends(cipher),
):
    item = get_or_404(session, SourceConnection, connection_id)
    try:
        item.status = "CONNECTED" if test_source(item, secret) else "FAILED"
    except Exception:
        item.status = "FAILED"
        item.last_tested_at = now_utc()
        session.commit()
        return {
            "status": item.status,
            "message": "Connection failed; verify source availability and credentials.",
        }
    item.last_tested_at = now_utc()
    session.commit()
    return {"status": item.status}


@app.post("/api/connections/{connection_id}/discover", dependencies=admin)
def discover_datasets(
    connection_id: int,
    session: Session = Depends(db_session),
    secret: CredentialCipher = Depends(cipher),
):
    connection = get_or_404(session, SourceConnection, connection_id)
    try:
        relations = discover(connection, secret)
    except Exception as exc:
        raise HTTPException(
            status_code=502, detail="Source discovery failed; verify access and connectivity."
        ) from exc
    for relation in relations:
        dataset = session.scalar(
            select(Dataset).where(
                Dataset.connection_id == connection.id,
                Dataset.schema_name == relation["schema_name"],
                Dataset.table_name == relation["table_name"],
            )
        )
        if dataset:
            dataset.columns, dataset.relation_type = relation["columns"], relation["relation_type"]
        else:
            session.add(Dataset(connection_id=connection.id, **relation))
    session.commit()
    return {"discovered": len(relations)}


@app.get("/api/datasets", dependencies=admin, response_model=list[DatasetResponse])
def list_datasets(
    session: Session = Depends(db_session),
    limit: int = Query(100, ge=1, le=500),
    offset: int = Query(0, ge=0),
):
    items = session.scalars(
        select(Dataset)
        .options(joinedload(Dataset.connection))
        .order_by(Dataset.id)
        .limit(limit)
        .offset(offset)
    ).unique()
    return [
        {
            "id": x.id,
            "connection_id": x.connection_id,
            "connection": x.connection.name,
            "schema": x.schema_name,
            "table": x.table_name,
            "type": x.relation_type,
            "monitored": x.monitored,
            "columns": x.columns,
        }
        for x in items
    ]


@app.get("/api/datasets/{dataset_id}", dependencies=admin)
def get_dataset(dataset_id: int, session: Session = Depends(db_session)):
    item = get_or_404(session, Dataset, dataset_id)
    return {
        "id": item.id,
        "schema": item.schema_name,
        "table": item.table_name,
        "monitored": item.monitored,
        "interval_minutes": item.interval_minutes,
        "columns": item.columns,
    }


@app.patch("/api/datasets/{dataset_id}/monitor", dependencies=admin)
def set_monitor(dataset_id: int, body: MonitorPatch, session: Session = Depends(db_session)):
    if body.interval_minutes not in INTERVALS:
        raise HTTPException(
            status_code=422, detail=f"interval_minutes must be one of {sorted(INTERVALS)}"
        )
    dataset = get_or_404(session, Dataset, dataset_id)
    dataset.monitored, dataset.interval_minutes = body.enabled, body.interval_minutes
    schedule = session.scalar(
        select(MonitorSchedule).where(MonitorSchedule.dataset_id == dataset.id)
    )
    if body.enabled:
        if schedule:
            schedule.interval_minutes, schedule.next_run_at, schedule.enabled = (
                body.interval_minutes,
                now_utc() + timedelta(minutes=body.interval_minutes),
                True,
            )
        else:
            session.add(
                MonitorSchedule(
                    dataset_id=dataset.id,
                    interval_minutes=body.interval_minutes,
                    next_run_at=now_utc() + timedelta(minutes=body.interval_minutes),
                )
            )
    elif schedule:
        schedule.enabled = False
    session.commit()
    return {"dataset_id": dataset.id, "monitored": dataset.monitored}


@app.post(
    "/api/datasets/{dataset_id}/scan",
    status_code=202,
    dependencies=admin,
    response_model=ScanResponse,
)
def manual_scan(
    dataset_id: int,
    session: Session = Depends(db_session),
    secret: CredentialCipher = Depends(cipher),
):
    dataset = session.scalar(
        select(Dataset).options(joinedload(Dataset.connection)).where(Dataset.id == dataset_id)
    )
    if not dataset:
        raise HTTPException(status_code=404, detail="Dataset not found")
    run = run_scan(session, dataset, secret)
    session.commit()
    return scan_payload(run)


@app.get("/api/datasets/{dataset_id}/profile", dependencies=admin)
def dataset_profile(dataset_id: int, session: Session = Depends(db_session)):
    get_or_404(session, Dataset, dataset_id)
    profile = session.scalar(
        select(DatasetProfile)
        .where(DatasetProfile.dataset_id == dataset_id)
        .order_by(DatasetProfile.scanned_at.desc())
    )
    if not profile:
        raise HTTPException(status_code=404, detail="No profile yet; trigger a scan first.")
    return profile_payload(profile)


@app.get("/api/datasets/{dataset_id}/history", dependencies=admin)
def dataset_history(
    dataset_id: int, session: Session = Depends(db_session), limit: int = Query(100, ge=1, le=500)
):
    get_or_404(session, Dataset, dataset_id)
    return [
        profile_payload(x)
        for x in session.scalars(
            select(DatasetProfile)
            .where(DatasetProfile.dataset_id == dataset_id)
            .order_by(DatasetProfile.scanned_at.desc())
            .limit(limit)
        )
    ]


@app.get("/api/checks", dependencies=admin)
def list_checks(session: Session = Depends(db_session), dataset_id: int | None = None):
    query = select(CheckDefinition).order_by(CheckDefinition.id)
    if dataset_id is not None:
        query = query.where(CheckDefinition.dataset_id == dataset_id)
    return [check_payload(x) for x in session.scalars(query)]


@app.post("/api/checks", status_code=201, dependencies=admin)
def create_check(body: CheckCreate, dataset_id: int, session: Session = Depends(db_session)):
    get_or_404(session, Dataset, dataset_id)
    if body.check_type.upper() not in SUPPORTED_CHECKS:
        raise HTTPException(status_code=422, detail="Unsupported check type")
    item = CheckDefinition(dataset_id=dataset_id, **body.model_dump())
    session.add(item)
    session.commit()
    return check_payload(item)


@app.patch("/api/checks/{check_id}", dependencies=admin)
def update_check(check_id: int, body: CheckPatch, session: Session = Depends(db_session)):
    item = get_or_404(session, CheckDefinition, check_id)
    values = body.model_dump(exclude_unset=True)
    if values.get("check_type") and values["check_type"].upper() not in SUPPORTED_CHECKS:
        raise HTTPException(status_code=422, detail="Unsupported check type")
    for key, value in values.items():
        setattr(item, key, value)
    session.commit()
    return check_payload(item)


@app.delete("/api/checks/{check_id}", status_code=204, dependencies=admin)
def delete_check(check_id: int, session: Session = Depends(db_session)):
    session.delete(get_or_404(session, CheckDefinition, check_id))
    session.commit()
    return Response(status_code=204)


@app.post("/api/checks/{check_id}/execute", status_code=202, dependencies=admin)
def execute_check(
    check_id: int,
    session: Session = Depends(db_session),
    secret: CredentialCipher = Depends(cipher),
):
    check = get_or_404(session, CheckDefinition, check_id)
    dataset = session.scalar(
        select(Dataset)
        .options(joinedload(Dataset.connection))
        .where(Dataset.id == check.dataset_id)
    )
    run = run_scan(session, dataset, secret)
    session.commit()
    return scan_payload(run)


@app.get("/api/scans", dependencies=admin)
def list_scans(
    session: Session = Depends(db_session),
    limit: int = Query(100, ge=1, le=500),
    offset: int = Query(0, ge=0),
):
    return [
        scan_payload(x)
        for x in session.scalars(
            select(ScanRun).order_by(ScanRun.created_at.desc()).limit(limit).offset(offset)
        )
    ]


@app.get("/api/scans/{scan_id}", dependencies=admin)
def scan_detail(scan_id: int, session: Session = Depends(db_session)):
    run = get_or_404(session, ScanRun, scan_id)
    return {**scan_payload(run), "results": [result_payload(r) for r in run.results]}


@app.get("/api/scans/{scan_id}/results", dependencies=admin)
def scan_results(scan_id: int, session: Session = Depends(db_session)):
    get_or_404(session, ScanRun, scan_id)
    return [
        result_payload(x)
        for x in session.scalars(
            select(CheckResult).where(CheckResult.scan_id == scan_id).order_by(CheckResult.id)
        )
    ]


@app.get("/api/alerts", dependencies=admin, response_model=list[AlertResponse])
def list_alerts(
    session: Session = Depends(db_session),
    status: str | None = None,
    severity: str | None = None,
    dataset_id: int | None = None,
    limit: int = Query(100, ge=1, le=500),
    offset: int = Query(0, ge=0),
):
    query = select(Alert).order_by(Alert.created_at.desc())
    if status:
        query = query.where(Alert.status == status.upper())
    if severity:
        query = query.where(Alert.severity == severity.upper())
    if dataset_id:
        query = query.where(Alert.dataset_id == dataset_id)
    return [alert_payload(x) for x in session.scalars(query.limit(limit).offset(offset))]


@app.get("/api/alerts/{alert_id}", dependencies=admin)
def get_alert(alert_id: int, session: Session = Depends(db_session)):
    return alert_payload(get_or_404(session, Alert, alert_id))


@app.post("/api/alerts/{alert_id}/acknowledge", dependencies=admin)
def acknowledge_alert(alert_id: int, session: Session = Depends(db_session)):
    item = get_or_404(session, Alert, alert_id)
    if item.status == "OPEN":
        item.status = "ACKNOWLEDGED"
        session.commit()
    return alert_payload(item)


@app.post("/api/alerts/{alert_id}/resolve", dependencies=admin)
def resolve_alert(alert_id: int, session: Session = Depends(db_session)):
    item = get_or_404(session, Alert, alert_id)
    item.status, item.resolved_at = "RESOLVED", now_utc()
    session.commit()
    return alert_payload(item)


@app.get("/api/lineage", dependencies=admin)
def lineage(session: Session = Depends(db_session)):
    datasets = list(session.scalars(select(Dataset).order_by(Dataset.id)))
    edges = list(session.scalars(select(LineageEdge).order_by(LineageEdge.id)))
    return {
        "nodes": [{"id": d.id, "name": f"{d.schema_name}.{d.table_name}"} for d in datasets],
        "edges": [
            {
                "id": e.id,
                "upstream_id": e.upstream_id,
                "downstream_id": e.downstream_id,
                "source": e.source,
            }
            for e in edges
        ],
    }


@app.post("/api/lineage/edges", status_code=201, dependencies=admin)
def create_edge(body: EdgeCreate, session: Session = Depends(db_session)):
    if body.upstream_id == body.downstream_id:
        raise HTTPException(status_code=422, detail="A dataset cannot depend on itself")
    get_or_404(session, Dataset, body.upstream_id)
    get_or_404(session, Dataset, body.downstream_id)
    edge = LineageEdge(**body.model_dump())
    session.add(edge)
    try:
        session.commit()
    except IntegrityError as exc:
        session.rollback()
        raise HTTPException(status_code=409, detail="Lineage edge already exists") from exc
    return {"id": edge.id, **body.model_dump(), "source": edge.source}


@app.delete("/api/lineage/edges/{edge_id}", status_code=204, dependencies=admin)
def delete_edge(edge_id: int, session: Session = Depends(db_session)):
    session.delete(get_or_404(session, LineageEdge, edge_id))
    session.commit()
    return Response(status_code=204)


@app.get("/api/demo/scenarios", dependencies=admin)
def demo_scenarios():
    return {
        "enabled": get_settings().demo_mode,
        "scenarios": [{"id": name, **item} for name, item in SCENARIOS.items()],
    }


@app.post("/api/demo/scenarios/{scenario}/run", dependencies=admin)
def demo_scenario_run(scenario: str):
    try:
        return apply_scenario(scenario)
    except ValueError as exc:
        raise HTTPException(status_code=403, detail=str(exc)) from exc
    except Exception as exc:
        logging.getLogger(__name__).exception("Bundled demo scenario failed")
        raise HTTPException(status_code=502, detail="Demo scenario could not be applied.") from exc


@app.post("/api/demo/reset", dependencies=admin)
def demo_reset():
    try:
        return reset_demo()
    except ValueError as exc:
        raise HTTPException(status_code=403, detail=str(exc)) from exc
    except Exception as exc:
        logging.getLogger(__name__).exception("Bundled demo reset failed")
        raise HTTPException(status_code=502, detail="Bundled demo reset failed.") from exc


@app.get("/api/reports/quality", dependencies=admin)
def quality_report(session: Session = Depends(db_session), format: str = "json"):
    profiles = list(
        session.scalars(select(DatasetProfile).order_by(DatasetProfile.scanned_at.desc()))
    )
    rows = [
        {
            "dataset_id": p.dataset_id,
            "scanned_at": p.scanned_at.isoformat(),
            "row_count": p.row_count,
            "quality_score": p.quality_score,
        }
        for p in profiles
    ]
    return export(rows, format, "quality-report")


@app.get("/api/reports/alerts", dependencies=admin)
def alert_report(session: Session = Depends(db_session), format: str = "json"):
    rows = [
        alert_payload(a) for a in session.scalars(select(Alert).order_by(Alert.created_at.desc()))
    ]
    return export(rows, format, "alerts-report")


@app.get("/api/reports/datasets/{dataset_id}", dependencies=admin)
def dataset_report(dataset_id: int, session: Session = Depends(db_session), format: str = "json"):
    get_or_404(session, Dataset, dataset_id)
    rows = [
        profile_payload(p)
        for p in session.scalars(
            select(DatasetProfile)
            .where(DatasetProfile.dataset_id == dataset_id)
            .order_by(DatasetProfile.scanned_at.desc())
        )
    ]
    return export(rows, format, f"dataset-{dataset_id}-report")


def get_or_404(session: Session, model, item_id: int):
    item = session.get(model, item_id)
    if item is None:
        raise HTTPException(status_code=404, detail=f"{model.__name__} not found")
    return item


def profile_payload(item: DatasetProfile) -> dict[str, Any]:
    return {
        "id": item.id,
        "dataset_id": item.dataset_id,
        "row_count": item.row_count,
        "exact_count": item.exact_count,
        "profile": item.profile,
        "quality_score": item.quality_score,
        "scanned_at": item.scanned_at,
    }


def check_payload(item: CheckDefinition) -> dict[str, Any]:
    return {
        "id": item.id,
        "dataset_id": item.dataset_id,
        "name": item.name,
        "check_type": item.check_type,
        "config": item.config,
        "enabled": item.enabled,
    }


def result_payload(item: CheckResult) -> dict[str, Any]:
    return {
        "id": item.id,
        "check_type": item.check_type,
        "status": item.status,
        "severity": item.severity,
        "observed": item.observed,
        "expected": item.expected,
        "message": item.message,
        "duration_ms": item.duration_ms,
    }


def alert_payload(item: Alert) -> dict[str, Any]:
    return {
        "id": item.id,
        "dataset_id": item.dataset_id,
        "title": item.title,
        "description": item.description,
        "severity": item.severity,
        "status": item.status,
        "created_at": item.created_at,
        "resolved_at": item.resolved_at,
    }


def export(rows: list[dict[str, Any]], fmt: str, filename: str):
    if fmt.lower() == "csv":
        output = io.StringIO()
        if rows:
            writer = csv.DictWriter(output, fieldnames=list(rows[0]))
            writer.writeheader()
            writer.writerows(rows)
        return Response(
            output.getvalue(),
            media_type="text/csv",
            headers={"Content-Disposition": f'attachment; filename="{filename}.csv"'},
        )
    if fmt.lower() != "json":
        raise HTTPException(status_code=422, detail="format must be csv or json")
    return rows
