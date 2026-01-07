import time
from datetime import datetime, timedelta, timezone

from config import RETRY_BASE_DELAY


def calculate_backoff_delay(attempt: int) -> float:
    """Return delay in seconds: base_delay * (2 ** attempt)."""
    return RETRY_BASE_DELAY * (2 ** attempt)


def calculate_next_retry_at(attempt: int) -> datetime:
    delay = calculate_backoff_delay(attempt)
    return datetime.now(timezone.utc) + timedelta(seconds=delay)


def sleep_for_backoff(attempt: int) -> None:
    time.sleep(calculate_backoff_delay(attempt))
