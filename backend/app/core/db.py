from functools import lru_cache
import os
from pathlib import Path

from dotenv import load_dotenv
from sqlalchemy import create_engine, text
from sqlalchemy.engine import make_url
from sqlalchemy.exc import SQLAlchemyError

# Avoid searching above the backend root for credentials.
load_dotenv(Path(__file__).resolve().parents[2] / ".env")


@lru_cache(maxsize=1)
def get_engine():
    """Initialize on first DB request, keeping health and templates independent."""
    dsn = os.getenv("DATABASE_URL", "").strip()
    if not dsn:
        raise SQLAlchemyError("Set DATABASE_URL before using PostgreSQL")
    try:
        url = make_url(dsn)
        if url.drivername not in ("postgres", "postgresql", "postgresql+psycopg"):
            raise ValueError
        return create_engine(
            url.set(drivername="postgresql+psycopg"),
            pool_pre_ping=True,
            pool_size=2 if os.getenv("VERCEL") else 3,
            max_overflow=2,
            pool_timeout=8,
            connect_args={"connect_timeout": 8, "prepare_threshold": None},
        )
    except (ValueError, SQLAlchemyError):
        raise SQLAlchemyError("Check the PostgreSQL DATABASE_URL format") from None


def sql(c, q, **p):
    return c.execute(text(q), p)


def scope(c):
    sql(c, "set local search_path=swiftship,extensions,public")
    sql(c, "set local statement_timeout='20s'")
