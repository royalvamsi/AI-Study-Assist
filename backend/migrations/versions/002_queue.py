"""Durable ingestion leases."""

import sqlalchemy as sa
from alembic import op

revision = "002"
down_revision = "001"


def upgrade():
    meta = sa.MetaData()
    sa.Table(
        "ingestion_jobs",
        meta,
        sa.Column("id", sa.String, primary_key=True),
        sa.Column("owner", sa.String, index=True),
        sa.Column("payload", sa.LargeBinary),
        sa.Column("bucket", sa.String),
        sa.Column("extension", sa.String),
        sa.Column("lease", sa.Float, index=True),
        sa.Column("attempts", sa.Integer),
    )
    meta.create_all(op.get_bind(), checkfirst=True)


def downgrade():
    if op.get_bind().scalar(sa.text("select count(*) from ingestion_jobs")):
        raise RuntimeError("Drain pending uploads first")
    op.drop_table("ingestion_jobs")
