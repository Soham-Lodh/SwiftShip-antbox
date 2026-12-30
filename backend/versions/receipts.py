from pathlib import Path
from alembic import op

revision = "swiftship_002"
down_revision = "swiftship_001"


def upgrade():
    for stmt in (
        (Path(__file__).resolve().parents[1] / "receipts.sql").read_text().split(";")
    ):
        if stmt.strip():
            op.execute(stmt)


def downgrade():
    raise RuntimeError("Preserve retry receipts")
