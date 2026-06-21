import logging
import sys

from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker

from config import DATABASE_URL
from db.models import Base

logger = logging.getLogger(__name__)

engine = create_engine(DATABASE_URL, pool_pre_ping=True)
SessionLocal = sessionmaker(bind=engine, autocommit=False, autoflush=False)


def init_db() -> None:
    try:
        Base.metadata.create_all(bind=engine)
    except Exception as exc:
        logger.error(
            "Failed to connect to PostgreSQL at %s. "
            "Ensure PostgreSQL is running (docker-compose up) and DATABASE_URL is correct.",
            DATABASE_URL,
        )
        logger.error("Error: %s", exc)
        sys.exit(1)


def get_session():
    return SessionLocal()
