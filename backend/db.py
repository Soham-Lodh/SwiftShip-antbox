from dotenv import load_dotenv
from sqlalchemy import create_engine, text
import os

load_dotenv()
engine = create_engine(
    os.environ["DATABASE_URL"].replace("postgresql://", "postgresql+psycopg://"),
    pool_pre_ping=True,
    pool_size=3,
    max_overflow=2,
    connect_args={"connect_timeout": 8, "prepare_threshold": None},
)


def sql(c, q, **p):
    return c.execute(text(q), p)


def scope(c):
    sql(c, "set local search_path=swiftship,extensions,public")
    sql(c, "set local statement_timeout='20s'")
