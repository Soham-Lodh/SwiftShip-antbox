from alembic import op

revision = "swiftship_004"
down_revision = "swiftship_003"


def upgrade():
    op.execute("alter table swiftship.settlements add column if not exists dataset text")
    op.execute(
        "alter table swiftship.settlements add column if not exists verification text not null default 'Operator recorded'"
    )
    op.execute("alter table swiftship.settlements add column if not exists source_id text")
    op.execute(
        "do $$ begin alter table swiftship.settlements add constraint settlement_verification_check check (verification in ('Operator recorded','Source confirmed')); exception when duplicate_object then null; end $$"
    )
    op.execute("alter table swiftship.audit add column if not exists dataset text")


def downgrade():
    raise RuntimeError("Preserve financial outcome history")
