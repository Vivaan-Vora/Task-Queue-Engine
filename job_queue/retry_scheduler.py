import logging
import time
from datetime import datetime, timezone

from sqlalchemy import select

from config import RETRY_SCHEDULER_INTERVAL
from db.models import JobModel
from db.session import get_session
from job_queue.broker import Broker

logger = logging.getLogger(__name__)


def _utcnow() -> datetime:
    return datetime.now(timezone.utc)


def run_retry_scheduler() -> None:
    logging.basicConfig(
        level=logging.INFO,
        format="%(asctime)s [retry-scheduler] %(levelname)s %(message)s",
    )
    broker = Broker()
    logger.info("Retry scheduler started")

    while True:
        try:
            session = get_session()
            try:
                now = _utcnow()
                stmt = select(JobModel).where(
                    JobModel.status == "pending",
                    JobModel.next_retry_at.is_not(None),
                    JobModel.next_retry_at <= now,
                )
                jobs = session.scalars(stmt).all()

                for job in jobs:
                    job.next_retry_at = None
                    job.updated_at = now
                    session.commit()
                    broker.enqueue(str(job.id))
                    logger.info("Re-queued job %s for retry attempt %d", job.id, job.retries)
            except Exception as exc:
                session.rollback()
                logger.exception("Retry scheduler error: %s", exc)
            finally:
                session.close()

            time.sleep(RETRY_SCHEDULER_INTERVAL)
        except KeyboardInterrupt:
            logger.info("Retry scheduler shutting down")
            break
