from dataclasses import dataclass
from datetime import datetime
from uuid import UUID


@dataclass
class Job:
    id: UUID
    task_name: str
    payload: dict
    status: str
    retries: int
    error_message: str | None
    next_retry_at: datetime | None
    created_at: datetime
    updated_at: datetime

    def to_dict(self) -> dict:
        return {
            "id": str(self.id),
            "task_name": self.task_name,
            "payload": self.payload,
            "status": self.status,
            "retries": self.retries,
            "error_message": self.error_message,
            "next_retry_at": self.next_retry_at.isoformat() if self.next_retry_at else None,
            "created_at": self.created_at.isoformat(),
            "updated_at": self.updated_at.isoformat(),
        }
