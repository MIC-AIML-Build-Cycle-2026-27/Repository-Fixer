"""Create or upgrade the database tables.  Run with:  python -m src.db.init_db

Safe to run any time. A new database gets every table. A database from before migrations
existed (made by the old `create_all`) is upgraded in place, keeping its data.
"""

from pathlib import Path

from alembic import command
from alembic.config import Config
from sqlalchemy import inspect
from sqlalchemy.engine import Engine

from src.db.session import get_engine

MIGRATIONS_DIR = Path(__file__).resolve().parent / "migrations"
INITIAL_REVISION = "0001"  # the schema that `create_all` used to make


def _alembic_config() -> Config:
    config = Config()
    config.set_main_option("script_location", str(MIGRATIONS_DIR).replace("%", "%%"))
    return config


def upgrade_database(engine: Engine | None = None) -> None:
    engine = engine or get_engine()
    config = _alembic_config()
    with engine.begin() as connection:
        config.attributes["connection"] = connection
        tables = inspect(connection).get_table_names()
        if "runs" in tables and "alembic_version" not in tables:
            # Made by the old create_all: it already matches revision 0001.
            command.stamp(config, INITIAL_REVISION)
        command.upgrade(config, "head")


def main() -> None:
    upgrade_database()
    print("Database is up to date.")


if __name__ == "__main__":
    main()
