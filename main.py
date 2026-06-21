import logging

import uvicorn
from fastapi import FastAPI

from api.routes import router
from config import API_HOST, API_PORT
from db.session import init_db

logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s [api] %(levelname)s %(message)s",
)

app = FastAPI(
    title="Python Task Queue",
    description="Production-grade distributed task queue with Redis and PostgreSQL",
    version="1.0.0",
)

app.include_router(router)


@app.on_event("startup")
def on_startup() -> None:
    init_db()


if __name__ == "__main__":
    uvicorn.run("main:app", host=API_HOST, port=API_PORT, reload=False)
