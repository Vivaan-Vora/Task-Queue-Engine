import uuid
from datetime import datetime, timezone

from fastapi import APIRouter, HTTPException, Query
from pydantic import BaseModel, Field
from sqlalchemy import select

from db.models import JobModel
from db.session import get_session
from job_queue.broker import Broker
from job_queue.job import Job

router = APIRouter()


class EnqueueRequest(BaseModel):
    task: str = Field(..., description="Registered task name")
    payload: dict = Field(default_factory=dict)


class JobResponse(BaseModel):
    id: str
    task_name: str
    payload: dict
    status: str
    retries: int
    error_message: str | None
    next_retry_at: str | None
    created_at: str
    updated_at: str


def _job_from_model(model: JobModel) -> Job:
    return Job(
        id=model.id,
        task_name=model.task_name,
        payload=model.payload,
        status=model.status,
        retries=model.retries,
        error_message=model.error_message,
        next_retry_at=model.next_retry_at,
        created_at=model.created_at,
        updated_at=model.updated_at,
    )


def _to_response(job: Job) -> JobResponse:
    data = job.to_dict()
    return JobResponse(**data)


@router.post("/jobs", response_model=JobResponse, status_code=201)
def enqueue_job(body: EnqueueRequest) -> JobResponse:
    from tasks.sample_tasks import TASK_REGISTRY

    if body.task not in TASK_REGISTRY:
        raise HTTPException(
            status_code=400,
            detail=f"Unknown task '{body.task}'. Available: {list(TASK_REGISTRY.keys())}",
        )

    session = get_session()
    try:
        job = JobModel(
            task_name=body.task,
            payload=body.payload,
            status="pending",
            retries=0,
        )
        session.add(job)
        session.commit()
        session.refresh(job)

        broker = Broker()
        broker.enqueue(str(job.id))

        return _to_response(_job_from_model(job))
    finally:
        session.close()


@router.get("/jobs/{job_id}", response_model=JobResponse)
def get_job(job_id: str) -> JobResponse:
    try:
        job_uuid = uuid.UUID(job_id)
    except ValueError:
        raise HTTPException(status_code=400, detail="Invalid job ID format")

    session = get_session()
    try:
        job = session.get(JobModel, job_uuid)
        if job is None:
            raise HTTPException(status_code=404, detail="Job not found")
        return _to_response(_job_from_model(job))
    finally:
        session.close()


@router.get("/jobs", response_model=list[JobResponse])
def list_jobs(
    status: str | None = Query(None, description="Filter by job status"),
) -> list[JobResponse]:
    session = get_session()
    try:
        stmt = select(JobModel).order_by(JobModel.created_at.desc())
        if status:
            stmt = stmt.where(JobModel.status == status)
        jobs = session.scalars(stmt).all()
        return [_to_response(_job_from_model(j)) for j in jobs]
    finally:
        session.close()


@router.delete("/jobs/{job_id}", response_model=JobResponse)
def cancel_job(job_id: str) -> JobResponse:
    try:
        job_uuid = uuid.UUID(job_id)
    except ValueError:
        raise HTTPException(status_code=400, detail="Invalid job ID format")

    session = get_session()
    try:
        job = session.get(JobModel, job_uuid)
        if job is None:
            raise HTTPException(status_code=404, detail="Job not found")

        if job.status != "pending":
            raise HTTPException(
                status_code=400,
                detail=(
                    f"Cannot cancel job with status '{job.status}'. "
                    "Only pending jobs can be cancelled."
                ),
            )

        job.status = "cancelled"
        job.updated_at = datetime.now(timezone.utc)
        session.commit()

        broker = Broker()
        broker.remove(str(job.id))

        return _to_response(_job_from_model(job))
    finally:
        session.close()
