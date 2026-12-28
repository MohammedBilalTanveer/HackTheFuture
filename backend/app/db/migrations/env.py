"""Alembic environment. Uses the connection handed over by `Database.migrate`, or
DATABASE_URL (via settings) when run from the `alembic` CLI."""

from alembic import context
from sqlalchemy import create_engine

from app.core.config import Settings
from app.db.models import Base

config = context.config
target_metadata = Base.metadata


def run_migrations() -> None:
    connection = config.attributes.get("connection")
    if connection is not None:
        context.configure(connection=connection, target_metadata=target_metadata)
        with context.begin_transaction():
            context.run_migrations()
        return
    dsn = Settings().database_dsn()
    if not dsn:
        raise SystemExit("DATABASE_URL is not set.")
    with create_engine(dsn).begin() as conn:
        context.configure(connection=conn, target_metadata=target_metadata)
        with context.begin_transaction():
            context.run_migrations()


run_migrations()
