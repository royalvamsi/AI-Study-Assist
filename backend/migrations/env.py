import os
from alembic import context

os.environ["MANAGED_SCHEMA"] = "1"
from storage import db, meta

with db.connect() as connection:
    context.configure(connection=connection, target_metadata=meta)
    with context.begin_transaction():
        context.run_migrations()
