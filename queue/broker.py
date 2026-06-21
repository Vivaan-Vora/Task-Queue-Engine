import logging
import sys

import redis

from config import BRPOP_TIMEOUT, QUEUE_NAME, REDIS_URL

logger = logging.getLogger(__name__)


class Broker:
    def __init__(self) -> None:
        try:
            self._client = redis.from_url(REDIS_URL, decode_responses=True)
            self._client.ping()
        except redis.RedisError as exc:
            logger.error(
                "Failed to connect to Redis at %s. "
                "Ensure Redis is running (docker-compose up) and REDIS_URL is correct.",
                REDIS_URL,
            )
            logger.error("Error: %s", exc)
            sys.exit(1)

    def enqueue(self, job_id: str) -> None:
        self._client.lpush(QUEUE_NAME, job_id)

    def dequeue(self) -> str | None:
        result = self._client.brpop(QUEUE_NAME, timeout=BRPOP_TIMEOUT)
        if result is None:
            return None
        _, job_id = result
        return job_id

    def remove(self, job_id: str) -> None:
        self._client.lrem(QUEUE_NAME, 0, job_id)
