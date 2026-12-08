"""Alembic environment: connects to the database from the app's settings."""

from alembic import context

from src.db.models import Base
from src.db.session import get_engine

config = context.config
target_metadata = Base.metadata


def _run(connection) -> None:
    context.configure(connection=connection, target_metadata=target_metadata)
    with context.begin_transaction():
        context.run_migrations()


def run_migrations_online() -> None:
    # init_db (and the tests) pass in a connection they manage themselves.
    connection = config.attributes.get("connection")
    if connection is not None:
        _run(connection)
    else:
        with get_engine().connect() as connection:
            _run(connection)


if context.is_offline_mode():
    raise RuntimeError("Offline mode is not supported. Run migrations against a database.")

run_migrations_online()
