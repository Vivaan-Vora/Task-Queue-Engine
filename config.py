import os
from dotenv import load_dotenv

load_dotenv()

REDIS_URL: str = os.getenv("REDIS_URL", "redis://localhost:6379/0")
DATABASE_URL: str = os.getenv(
    "DATABASE_URL",
    "postgresql://taskqueue:taskqueue@localhost:5432/taskqueue",
)
WORKER_COUNT: int = int(os.getenv("WORKER_COUNT", "2"))
MAX_RETRIES: int = int(os.getenv("MAX_RETRIES", "3"))
RETRY_BASE_DELAY: float = float(os.getenv("RETRY_BASE_DELAY", "1.0"))
QUEUE_NAME: str = os.getenv("QUEUE_NAME", "task_queue")
BRPOP_TIMEOUT: int = int(os.getenv("BRPOP_TIMEOUT", "5"))
API_HOST: str = os.getenv("API_HOST", "0.0.0.0")
API_PORT: int = int(os.getenv("API_PORT", "8000"))
RETRY_SCHEDULER_INTERVAL: float = float(os.getenv("RETRY_SCHEDULER_INTERVAL", "1.0"))
