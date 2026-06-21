# Python Task Queue

A production-grade distributed task queue built in pure Python with Redis and PostgreSQL. It spawns concurrent worker processes, handles automatic retries with exponential backoff, and tracks real-time job status — demonstrating core backend infrastructure patterns used in modern systems.

## Architecture

```
┌─────────────┐     LPUSH job_id      ┌──────────────┐
│   FastAPI   │ ────────────────────► │  Redis Queue │
│   API       │                       │  (BRPOP)     │
└──────┬──────┘                       └──────┬───────┘
       │                                     │
       │ create/read/update                  │ dequeue job_id
       │ job records                         │
       ▼                                     ▼
┌─────────────┐                       ┌──────────────┐
│ PostgreSQL  │ ◄── status updates ──│   Workers    │
│ (source of  │                       │ (multiprocess)│
│  truth)     │                       └──────────────┘
└─────────────┘
```

Redis holds only pending job IDs. PostgreSQL stores full job state (status, payload, retries, errors).

## Quickstart

```bash
# Clone and configure
git clone https://github.com/vivaan-vora/task.git
cd task
cp .env.example .env

# Start Redis and PostgreSQL
docker-compose up -d

# Install dependencies
pip install -r requirements.txt

# Start workers (in one terminal)
python worker_runner.py

# Start API server (in another terminal)
python main.py
```

The API is available at `http://localhost:8000`. Interactive docs at `http://localhost:8000/docs`.

## API Usage

### Enqueue a job

```bash
curl -X POST http://localhost:8000/jobs \
  -H "Content-Type: application/json" \
  -d '{"task": "send_email", "payload": {"to": "user@example.com", "subject": "Hello"}}'
```

### Get job status

```bash
curl http://localhost:8000/jobs/{job_id}
```

### List all jobs

```bash
curl http://localhost:8000/jobs
```

### List jobs by status

```bash
curl "http://localhost:8000/jobs?status=pending"
curl "http://localhost:8000/jobs?status=success"
curl "http://localhost:8000/jobs?status=dead"
```

### Cancel a pending job

```bash
curl -X DELETE http://localhost:8000/jobs/{job_id}
```

## Sample Tasks

| Task name         | Description                          | Duration |
|-------------------|--------------------------------------|----------|
| `send_email`      | Simulates sending an email           | ~1s      |
| `resize_image`    | Simulates image processing           | ~2s      |
| `generate_report` | Slow computation, 30% failure rate   | ~3s      |

Example:

```bash
curl -X POST http://localhost:8000/jobs \
  -H "Content-Type: application/json" \
  -d '{"task": "generate_report", "payload": {"report_id": "monthly-2024"}}'
```

## Configuration

| Variable           | Default                                              | Description                          |
|--------------------|------------------------------------------------------|--------------------------------------|
| `REDIS_URL`        | `redis://localhost:6379/0`                           | Redis connection URL                 |
| `DATABASE_URL`     | `postgresql://taskqueue:taskqueue@localhost:5432/taskqueue` | PostgreSQL connection URL   |
| `WORKER_COUNT`     | `2`                                                  | Number of worker processes to spawn  |
| `MAX_RETRIES`      | `3`                                                  | Max retry attempts before job is dead |
| `RETRY_BASE_DELAY` | `1.0`                                                | Base delay (seconds) for exponential backoff |
| `QUEUE_NAME`       | `task_queue`                                         | Redis list key for the job queue     |
| `BRPOP_TIMEOUT`    | `5`                                                  | BRPOP timeout in seconds (clean shutdown) |
| `API_HOST`         | `0.0.0.0`                                            | API server host                      |
| `API_PORT`         | `8000`                                               | API server port                      |

## How to Add a New Task

1. **Define the task function** in `tasks/sample_tasks.py` (or a new module):

```python
def my_task(payload: dict) -> None:
    # Your logic here
    pass
```

2. **Register it** in `TASK_REGISTRY`:

```python
TASK_REGISTRY = {
    ...
    "my_task": my_task,
}
```

3. **Enqueue via API**:

```bash
curl -X POST http://localhost:8000/jobs \
  -H "Content-Type: application/json" \
  -d '{"task": "my_task", "payload": {"key": "value"}}'
```

## Job Lifecycle

```
pending → running → success
                  → failed → pending (retry with backoff)
                           → dead (max retries exceeded)

pending → cancelled (via DELETE endpoint)
```

## Project Structure

```
├── queue/
│   ├── broker.py         # Redis enqueue/dequeue
│   ├── worker.py         # Worker process loop
│   ├── job.py            # Job dataclass
│   └── retry.py          # Exponential backoff
├── db/
│   ├── models.py         # SQLAlchemy models
│   └── session.py        # PostgreSQL session management
├── tasks/
│   └── sample_tasks.py   # Task functions + TASK_REGISTRY
├── api/
│   └── routes.py         # FastAPI routes
├── main.py               # API entry point
├── worker_runner.py      # Worker process spawner
├── config.py             # Environment configuration
├── requirements.txt
├── .env.example
└── docker-compose.yml
```
