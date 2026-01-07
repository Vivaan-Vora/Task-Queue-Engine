import logging
import multiprocessing
import signal
import sys

from config import WORKER_COUNT
from db.session import init_db
from job_queue.retry_scheduler import run_retry_scheduler
from job_queue.worker import run_worker

logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s [runner] %(levelname)s %(message)s",
)
logger = logging.getLogger(__name__)


def main() -> None:
    init_db()
    logger.info("Starting %d worker processes", WORKER_COUNT)

    processes: list[multiprocessing.Process] = []

    scheduler = multiprocessing.Process(
        target=run_retry_scheduler, name="retry-scheduler"
    )
    scheduler.start()
    processes.append(scheduler)
    logger.info("Spawned retry-scheduler (pid=%d)", scheduler.pid)

    for i in range(WORKER_COUNT):
        proc = multiprocessing.Process(target=run_worker, args=(i,), name=f"worker-{i}")
        proc.start()
        processes.append(proc)
        logger.info("Spawned worker-%d (pid=%d)", i, proc.pid)

    def shutdown(signum, frame) -> None:
        logger.info("Received signal %s, shutting down workers...", signum)
        for proc in processes:
            if proc.is_alive():
                proc.terminate()
        for proc in processes:
            proc.join(timeout=10)
        sys.exit(0)

    signal.signal(signal.SIGINT, shutdown)
    signal.signal(signal.SIGTERM, shutdown)

    for proc in processes:
        proc.join()


if __name__ == "__main__":
    main()
