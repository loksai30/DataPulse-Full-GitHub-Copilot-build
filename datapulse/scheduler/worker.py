import logging
import time
from datetime import datetime, timedelta, timezone

from sqlalchemy import select

from datapulse.core.config import get_settings
from datapulse.core.security import CredentialCipher
from datapulse.database.models import Dataset, MonitorSchedule, ScanRun
from datapulse.database.session import SessionLocal
from datapulse.services.scans import run_scan

logging.basicConfig(level=get_settings().log_level)
logger = logging.getLogger("datapulse.worker")


def run_once() -> bool:
    """Claim and execute at most one due schedule under a PostgreSQL row lock."""
    now = datetime.now(timezone.utc)
    with SessionLocal() as session:
        try:
            with session.begin():
                schedule = session.scalar(
                    select(MonitorSchedule)
                    .where(
                        MonitorSchedule.enabled.is_(True),
                        MonitorSchedule.next_run_at <= now,
                    )
                    .order_by(MonitorSchedule.next_run_at)
                    .with_for_update(skip_locked=True)
                    .limit(1)
                )
                if schedule is None:
                    return False
                dataset = session.scalar(select(Dataset).where(Dataset.id == schedule.dataset_id))
                if dataset is None or not dataset.monitored:
                    schedule.enabled = False
                    return True
                schedule.next_run_at = now + timedelta(minutes=schedule.interval_minutes)
                schedule.locked_at = now
                schedule.attempts += 1
                run_scan(session, dataset, CredentialCipher(get_settings().encryption_key))
                schedule.locked_at = None
            return True
        except Exception:
            logger.exception("Scheduled scan failed")
            return True


def recover_interrupted(max_age_minutes: int = 15) -> int:
    cutoff = datetime.now(timezone.utc) - timedelta(minutes=max_age_minutes)
    with SessionLocal.begin() as session:
        stale = list(
            session.scalars(
                select(MonitorSchedule)
                .where(MonitorSchedule.locked_at < cutoff)
                .with_for_update(skip_locked=True)
            )
        )
        for schedule in stale:
            schedule.locked_at = None
            schedule.next_run_at = datetime.now(timezone.utc)
            session.query(ScanRun).filter(
                ScanRun.dataset_id == schedule.dataset_id, ScanRun.status == "RUNNING"
            ).update(
                {
                    "status": "INTERRUPTED",
                    "completed_at": datetime.now(timezone.utc),
                    "error": "Worker lease expired",
                },
                synchronize_session=False,
            )
        return len(stale)


def main() -> None:
    logger.info("DataPulse worker started")
    recover_interrupted()
    while True:
        if not run_once():
            time.sleep(2)


if __name__ == "__main__":
    main()
