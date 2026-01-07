# Solum

A production-grade distributed task queue built in pure Python with Redis and PostgreSQL. Solum spawns concurrent workers, handles automatic retries with exponential backoff, and tracks real-time job status — demonstrating core backend infrastructure patterns used in modern systems.

<p align="center">
  <img src="docs/images/dashboard-brand.png" alt="Solum Task Queue" width="720" />
</p>

## Architecture

```
┌─────────────┐     LPUSH job_id      ┌──────────────┐
│   FastAPI   │ ────────────────────► │  Redis Queue │
│   API + UI  │                       │  (BRPOP)     │
└──────┬──────┘                       └──────┬───────┘
       │                                     │
       │ create/read/update                  │ dequeue job_id
       │ job records                         │
       ▼                                     ▼
┌─────────────┐     retry schedule    ┌──────────────┐
│ PostgreSQL  │ ◄──────────────────── │   Workers    │
│ (source of  │                       │ (multiprocess)│
│  truth)     │                       └──────────────┘
└─────────────┘
```

Redis holds only pending job IDs. PostgreSQL stores full job state (status, payload, retries, errors). A dedicated retry scheduler re-queues failed jobs after backoff delays without blocking worker processes.

<p align="center">
  <img src="docs/images/architecture-preview.png" alt="Solum Architecture Preview" width="640" />
</p>

## Quickstart

```bash
git clone https://github.com/Vivaan-Vora/Task-Queue-Engine.git
cd Task-Queue-Engine
cp .env.example .env

docker-compose up -d
pip install -r requirements.txt

# Terminal 1 — workers + retry scheduler
python worker_runner.py

# Terminal 2 — API and dashboard
python main.py
```

Open the dashboard at `http://localhost:8000`. API docs at `http://localhost:8000/docs`.

<p align="center">
  <img src="docs/images/solum-badge.png" alt="Solum Badge" width="200" />
</p>

## Retry Implementation Details

The exponential backoff retry engine was implemented from first principles and incorporates several practical design decisions that are essential in production task queues but frequently omitted in minimal implementations:

- **Base Delay Scaling** — Retry delay grows exponentially with each attempt using a configurable base delay, preventing thundering herd behavior under sustained failure conditions.
- **Per-Job Retry Tracking** — Retry count is stored in PostgreSQL alongside the full job record, making retry state durable across worker restarts and process crashes.
- **Dead Letter Behavior** — Jobs that exhaust all retry attempts transition to `dead` status and are preserved in PostgreSQL for inspection and manual intervention.
- **Decoupled Retry Scheduling** — The retry engine operates independently of the worker execution loop, so retry delays do not block worker processes from picking up other jobs.

## API Reference

**Enqueue a job**

```bash
curl -X POST http://localhost:8000/jobs \
  -H "Content-Type: application/json" \
  -d '{"task": "send_email", "payload": {"to": "user@example.com"}}'
```

**Get job status**

```bash
curl http://localhost:8000/jobs/{job_id}
```

**List all jobs**

```bash
curl http://localhost:8000/jobs
```

**Filter by status**

```bash
curl "http://localhost:8000/jobs?status=pending"
curl "http://localhost:8000/jobs?status=success"
curl "http://localhost:8000/jobs?status=dead"
```

**Cancel a pending job**

```bash
curl -X DELETE http://localhost:8000/jobs/{job_id}
```

## Sample Tasks

| Task | Description | Duration |
|------|-------------|----------|
| `send_email` | Simulates sending an email | ~1s |
| `resize_image` | Simulates image processing | ~2s |
| `generate_report` | Slow computation, 30% failure rate | ~3s |

## Adding a New Task

Define the task function in `tasks/sample_tasks.py` and register it in `TASK_REGISTRY`:

```python
def my_task(payload: dict) -> None:
    # Task logic here
    pass

TASK_REGISTRY = {
    ...
    "my_task": my_task,
}
```

Enqueue via API:

```bash
curl -X POST http://localhost:8000/jobs \
  -H "Content-Type: application/json" \
  -d '{"task": "my_task", "payload": {"key": "value"}}'
```

## Configuration

| Variable | Default | Description |
|----------|---------|-------------|
| `REDIS_URL` | `redis://localhost:6379/0` | Redis connection URL |
| `DATABASE_URL` | `postgresql://taskqueue:taskqueue@localhost:5432/taskqueue` | PostgreSQL connection URL |
| `WORKER_COUNT` | `2` | Number of worker processes to spawn |
| `MAX_RETRIES` | `3` | Max attempts before job is marked dead |
| `RETRY_BASE_DELAY` | `1.0` | Base delay in seconds for exponential backoff |
| `RETRY_SCHEDULER_INTERVAL` | `1.0` | Retry scheduler poll interval in seconds |
| `QUEUE_NAME` | `task_queue` | Redis list key for the job queue |
| `BRPOP_TIMEOUT` | `5` | BRPOP timeout in seconds for clean shutdown |
| `API_HOST` | `0.0.0.0` | API server host |
| `API_PORT` | `8000` | API server port |

## Job Lifecycle

```
pending → running → success
                  → pending (retry scheduled, backoff delay)
                  → dead (max retries exceeded)

pending → cancelled (via DELETE endpoint)
```

## Project Structure

```
├── job_queue/
│   ├── broker.py           # Redis enqueue/dequeue
│   ├── worker.py           # Worker process loop
│   ├── retry_scheduler.py  # Decoupled retry scheduling
│   ├── job.py              # Job dataclass
│   └── retry.py            # Exponential backoff
├── db/
│   ├── models.py           # SQLAlchemy models
│   └── session.py          # PostgreSQL session management
├── tasks/
│   └── sample_tasks.py     # Task functions + TASK_REGISTRY
├── api/
│   └── routes.py           # FastAPI routes
├── static/                 # Skwire design system dashboard
├── docs/images/            # README assets
├── main.py                 # API and UI entry point
├── worker_runner.py        # Worker and scheduler spawner
├── config.py               # Environment configuration
├── requirements.txt
├── .env.example
└── docker-compose.yml
```

## Summary

Solum is a complete, practical demonstration of applied distributed systems engineering — spanning Redis-backed job transport, durable PostgreSQL state management, multiprocess worker pool orchestration, exponential backoff retry logic with dead letter handling, and a fully observable HTTP control interface. The system is designed to be readable, modular, and extensible for future experimentation with priority queues, scheduled jobs, and worker autoscaling.
