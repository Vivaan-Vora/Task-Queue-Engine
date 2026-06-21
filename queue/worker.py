import logging
import sys
import uuid
from datetime import datetime, timezone

from config import MAX_RETRIES
from db.models import JobModel
from db.session import get_session
from queue.broker import Broker
from queue.retry import calculate_next_retry_at, sleep_for_backoff
from tasks.sample_tasks import TASK_REGISTRY

logger = logging.getLogger(__name__)


def _utcnow() -> datetime:
    return datetime.now(timezone.utc)


def run_worker(worker_id: int) -> None:
    logging.basicConfig(
        level=logging.INFO,
        format=f"%(asctime)s [worker-{worker_id}] %(levelname)s %(message)s",
    )
    broker = Broker()

    logger.info("Worker started")

    while True:
        try:
            job_id = broker.dequeue()
            if job_id is None:
                continue

            session = get_session()
            try:
                try:
                    job_uuid = uuid.UUID(job_id)
                except ValueError:
                    logger.warning("Invalid job ID %s from queue, skipping", job_id)
                    continue

                job = session.get(JobModel, job_uuid)
                if job is None:
                    logger.warning("Job %s not found in database, skipping", job_id)
                    continue

                if job.status in ("cancelled", "dead", "success"):
                    logger.info("Job %s has status %s, skipping", job_id, job.status)
                    continue

                if job.next_retry_at and job.next_retry_at > _utcnow():
                    broker.enqueue(job_id)
                    continue

                job.status = "running"
                job.updated_at = _utcnow()
                session.commit()

                task_fn = TASK_REGISTRY.get(job.task_name)
                if task_fn is None:
                    _mark_failed(
                        session,
                        job,
                        f"Unknown task: {job.task_name}",
                        broker,
                        retry=False,
                    )
                    continue

                try:
                    task_fn(job.payload)
                    job.status = "success"
                    job.error_message = None
                    job.next_retry_at = None
                    job.updated_at = _utcnow()
                    session.commit()
                    logger.info("Job %s completed successfully", job_id)
                except Exception as exc:
                    session.rollback()
                    job = session.get(JobModel, job_uuid)
                    if job is None:
                        continue
                    _mark_failed(session, job, str(exc), broker, retry=True)
                    logger.error("Job %s failed: %s", job_id, exc)
            except Exception as exc:
                session.rollback()
                logger.exception("Unexpected error processing job %s: %s", job_id, exc)
            finally:
                session.close()

        except KeyboardInterrupt:
            logger.info("Worker shutting down")
            break
        except Exception as exc:
            logger.exception("Worker loop error: %s", exc)


def _mark_failed(
    session,
    job: JobModel,
    error_message: str,
    broker: Broker,
    retry: bool,
) -> None:
    job.error_message = error_message
    job.updated_at = _utcnow()

    if retry and job.retries < MAX_RETRIES:
        attempt = job.retries
        job.retries += 1
        job.next_retry_at = calculate_next_retry_at(attempt)
        job.status = "pending"
        session.commit()
        logger.info(
            "Job %s scheduled for retry %d/%d at %s",
            job.id,
            job.retries,
            MAX_RETRIES,
            job.next_retry_at,
        )
        sleep_for_backoff(attempt)
        broker.enqueue(str(job.id))
    else:
        job.status = "dead"
        job.next_retry_at = None
        session.commit()
        logger.error("Job %s marked as dead after %d retries", job.id, job.retries)


if __name__ == "__main__":
    worker_id = int(sys.argv[1]) if len(sys.argv) > 1 else 0
    run_worker(worker_id)
