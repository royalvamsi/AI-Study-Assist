"""Adopt v2 SQL tables only after checking their column layout."""

import sqlalchemy as sa
from alembic import op

revision = "001"
down_revision = None


def upgrade():
    schema = sa.MetaData()
    for table in ("accounts", "sessions", "records"):
        key = (
            "email" if table == "accounts" else "token" if table == "sessions" else "id"
        )
        fields = [sa.Column(key, sa.String, primary_key=True)]
        if table == "accounts":
            fields.append(sa.Column("password", sa.String))
        else:
            fields.append(sa.Column("owner", sa.String, index=True))
            if table == "sessions":
                fields.append(sa.Column("expires", sa.Float))
            else:
                fields.extend(
                    [
                        sa.Column("kind", sa.String),
                        sa.Column("created", sa.Float),
                        sa.Column("data", sa.JSON),
                    ]
                )
        sa.Table(table, schema, *fields)
    connection = op.get_bind()
    schema.create_all(connection, checkfirst=True)
    for table in schema.tables.values():
        columns = {c["name"] for c in sa.inspect(connection).get_columns(table.name)}
        if columns != set(table.c.keys()):
            raise RuntimeError("Unexpected schema for " + table.name)


def downgrade():
    raise RuntimeError(
        "Restore the pre-migration snapshot instead of dropping accounts."
    )
