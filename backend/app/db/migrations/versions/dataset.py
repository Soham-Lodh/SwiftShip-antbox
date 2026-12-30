from alembic import op

revision = "swiftship_005"
down_revision = "swiftship_004"


def upgrade():
    op.execute("alter table swiftship.workspace add column if not exists dataset uuid")
    op.execute(
        "update swiftship.workspace set dataset=gen_random_uuid() where dataset is null"
    )
    op.execute(
        "alter table swiftship.workspace alter column dataset set default gen_random_uuid()"
    )
    op.execute("alter table swiftship.workspace alter column dataset set not null")
    # Re-tag the active dataset's history with its stable UUID. Older archived
    # history keeps its original fingerprint and stays isolated.
    op.execute(
        """update swiftship.audit a set dataset=w.dataset::text
           from swiftship.workspace w
           where a.w=w.id and a.dataset=w.fingerprint"""
    )
    op.execute(
        """update swiftship.settlements s set dataset=w.dataset::text
           from swiftship.workspace w
           where s.w=w.id and s.dataset=w.fingerprint"""
    )
    op.execute(
        "alter table swiftship.settlements drop constraint if exists settlements_w_proof_key"
    )
    op.execute(
        """create unique index if not exists settlements_proof_scope
           on swiftship.settlements(w,dataset,proof)"""
    )


def downgrade():
    raise RuntimeError("Preserve dataset identity history")
