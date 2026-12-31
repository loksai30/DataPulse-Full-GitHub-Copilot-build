import hashlib
from datetime import datetime, timezone

from sqlalchemy import select
from sqlalchemy.orm import Session

from datapulse.database.models import Alert


def upsert_alert(
    session: Session,
    dataset_id: int,
    title: str,
    description: str,
    severity: str,
    fingerprint_source: str,
) -> Alert:
    fingerprint = hashlib.sha256(f"{dataset_id}:{fingerprint_source}".encode()).hexdigest()
    alert = session.scalar(
        select(Alert).where(
            Alert.dataset_id == dataset_id,
            Alert.fingerprint == fingerprint,
            Alert.status != "RESOLVED",
        )
    )
    if alert:
        alert.title, alert.description, alert.severity = title, description, severity
        return alert
    alert = Alert(
        dataset_id=dataset_id,
        fingerprint=fingerprint,
        title=title,
        description=description,
        severity=severity,
        status="OPEN",
    )
    session.add(alert)
    session.flush()
    return alert


def resolve_alert(session: Session, alert: Alert) -> None:
    alert.status = "RESOLVED"
    alert.resolved_at = datetime.now(timezone.utc)
