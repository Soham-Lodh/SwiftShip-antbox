from pathlib import Path
from alembic import op

revision = "swiftship_001"
down_revision = None


def upgrade():
    for stmt in (
        (Path(__file__).resolve().parents[3] / "app" / "db" / "sql" / "schema.sql").read_text().split(";")
    ):
        if stmt.strip():
            op.execute(stmt)


def downgrade():
    raise RuntimeError("Preserve operational history")
