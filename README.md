# Solum

A production-grade distributed task queue built in pure Python with Redis and PostgreSQL.

## Quickstart

```bash
cp .env.example .env
docker-compose up -d
pip install -r requirements.txt
python worker_runner.py
python main.py
```
