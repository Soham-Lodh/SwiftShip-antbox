from alembic import context
from app.core.db import engine

with engine.begin() as c:
    context.configure(connection=c, version_table="swiftship_version")
    context.run_migrations()
