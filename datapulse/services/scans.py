import logging
import time
from datetime import datetime, timezone
from typing import Any

from sqlalchemy import select
from sqlalchemy.orm import Session

from datapulse.alerts.service import resolve_alert, upsert_alert
from datapulse.anomaly.volume import detect_volume_anomaly
from datapulse.connectors.postgres import count_duplicates, profile_dataset
from datapulse.core.config import get_settings
from datapulse.core.security import CredentialCipher
from datapulse.database.models import (
    Alert,
    CheckDefinition,
    CheckResult,
    Dataset,
    DatasetProfile,
    ScanRun,
)
from datapulse.quality.engine import evaluate_profile, quality_score

logger = logging.getLogger(__name__)


def run_scan(session: Session, dataset: Dataset, cipher: CredentialCipher) -> ScanRun:
    run = ScanRun(dataset_id=dataset.id, status="RUNNING", started_at=datetime.now(timezone.utc))
    session.add(run)
    session.flush()
    try:
        profile = profile_dataset(
            dataset, dataset.connection, cipher, get_settings().profile_timeout_ms
        )
        dataset.columns = profile["schema"]
        previous = session.scalar(
            select(DatasetProfile)
            .where(DatasetProfile.dataset_id == dataset.id)
            .order_by(DatasetProfile.scanned_at.desc())
            .limit(1)
        )
        definitions = list(
            session.scalars(
                select(CheckDefinition).where(
                    CheckDefinition.dataset_id == dataset.id, CheckDefinition.enabled.is_(True)
                )
            )
        )
        statuses: list[str] = []
        for definition in definitions:
            started = time.perf_counter()
            duplicate_count = None
            if definition.check_type.upper() in {"UNIQUE", "COMPOSITE_UNIQUE"}:
                columns = definition.config.get("columns") or [definition.config.get("column")]
                duplicate_count = count_duplicates(
                    dataset, dataset.connection, cipher, [c for c in columns if c]
                )
            outcome = evaluate_profile(
                definition.check_type, definition.config, profile, duplicate_count
            )
            statuses.append(outcome["status"])
            result = CheckResult(
                scan_id=run.id,
                check_type=definition.check_type,
                status=outcome["status"],
                severity=definition.config.get("severity", "WARNING"),
                observed=outcome.get("observed", {}),
                expected=outcome.get("expected", {}),
                message=outcome["message"],
                duration_ms=(time.perf_counter() - started) * 1000,
            )
            session.add(result)
            _sync_failure_alert(session, dataset.id, result, run.id)
        score = quality_score(statuses)
        session.add(
            DatasetProfile(
                dataset_id=dataset.id,
                row_count=profile["row_count"],
                exact_count=profile["exact_count"],
                profile=profile,
                quality_score=score,
            )
        )
        if previous:
            history = list(
                session.scalars(
                    select(DatasetProfile.row_count)
                    .where(DatasetProfile.dataset_id == dataset.id)
                    .order_by(DatasetProfile.scanned_at.desc())
                    .limit(31)
                )
            )
            anomaly = detect_volume_anomaly(profile["row_count"], history)
            if anomaly["status"] == "ANOMALOUS":
                upsert_alert(
                    session,
                    dataset.id,
                    "Unexpected row-count change",
                    anomaly["message"],
                    "WARNING",
                    "volume",
                )
            elif anomaly["status"] == "NORMAL":
                _resolve_fingerprint(session, dataset.id, "volume")
        run.status = "COMPLETED"
    except Exception as exc:
        logger.exception("Scan %s failed for dataset %s", run.id, dataset.id)
        run.status, run.error = "FAILED", type(exc).__name__
        upsert_alert(
            session,
            dataset.id,
            "Monitoring scan failed",
            f"Scan failed ({type(exc).__name__}); check source access and application logs.",
            "CRITICAL",
            "scan-error",
        )
    finally:
        run.completed_at = datetime.now(timezone.utc)
    session.flush()
    return run


def _sync_failure_alert(
    session: Session, dataset_id: int, result: CheckResult, scan_id: int
) -> None:
    fingerprint = f"check:{result.check_type}"
    if result.status == "FAILED":
        upsert_alert(
            session,
            dataset_id,
            f"{result.check_type} check failed",
            f"{result.message} (scan {scan_id})",
            result.severity,
            fingerprint,
        )
    elif result.status == "PASSED":
        _resolve_fingerprint(session, dataset_id, fingerprint)


def _resolve_fingerprint(session: Session, dataset_id: int, key: str) -> None:
    import hashlib

    fingerprint = hashlib.sha256(f"{dataset_id}:{key}".encode()).hexdigest()
    active = session.scalars(
        select(Alert).where(
            Alert.dataset_id == dataset_id,
            Alert.fingerprint == fingerprint,
            Alert.status != "RESOLVED",
        )
    )
    for alert in active:
        resolve_alert(session, alert)


def scan_payload(run: ScanRun) -> dict[str, Any]:
    return {
        "id": run.id,
        "dataset_id": run.dataset_id,
        "status": run.status,
        "started_at": run.started_at,
        "completed_at": run.completed_at,
        "created_at": run.created_at,
        "error": run.error,
    }
