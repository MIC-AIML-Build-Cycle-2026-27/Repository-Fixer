import pytest
from alembic.autogenerate import compare_metadata
from alembic.migration import MigrationContext
from sqlalchemy import create_engine, inspect, text

from src.db.init_db import upgrade_database
from src.db.models import Base

ALL_COLUMNS = {
    "id",
    "repo_full_name",
    "issue_number",
    "status",
    "attempts",
    "pr_url",
    "error",
    "branch",
    "created_at",
    "updated_at",
}

# The runs table exactly as `create_all` made it before migrations existed.
OLD_RUNS_TABLE = """
CREATE TABLE runs (
    id INTEGER NOT NULL PRIMARY KEY,
    repo_full_name VARCHAR(255) NOT NULL,
    issue_number INTEGER NOT NULL,
    status VARCHAR(32) NOT NULL,
    attempts INTEGER NOT NULL,
    pr_url VARCHAR(500),
    created_at DATETIME NOT NULL
)
"""


@pytest.fixture
def engine(tmp_path):
    engine = create_engine(f"sqlite:///{tmp_path / 'test.db'}")
    yield engine
    engine.dispose()


def _columns(engine) -> set[str]:
    return {column["name"] for column in inspect(engine).get_columns("runs")}


def test_a_new_database_gets_every_column(engine):
    upgrade_database(engine)
    assert _columns(engine) == ALL_COLUMNS


def test_running_the_upgrade_twice_is_harmless(engine):
    upgrade_database(engine)
    upgrade_database(engine)
    assert _columns(engine) == ALL_COLUMNS


def test_an_old_database_is_upgraded_without_losing_data(engine):
    with engine.begin() as connection:
        connection.execute(text(OLD_RUNS_TABLE))
        connection.execute(
            text(
                "INSERT INTO runs (repo_full_name, issue_number, status, attempts, created_at) "
                "VALUES ('org/repo', 3, 'failed', 2, '2026-01-01 10:00:00')"
            )
        )

    upgrade_database(engine)

    assert _columns(engine) == ALL_COLUMNS
    with engine.connect() as connection:
        row = connection.execute(text("SELECT * FROM runs")).mappings().one()
        version = connection.execute(text("SELECT version_num FROM alembic_version")).scalar()
    assert row["repo_full_name"] == "org/repo"
    assert row["issue_number"] == 3
    assert row["status"] == "failed"
    assert row["attempts"] == 2
    assert row["updated_at"] == row["created_at"]  # old rows start with updated_at = created_at
    assert row["error"] is None
    assert row["branch"] is None
    assert version == "0002"


def test_the_models_and_the_migrations_agree(engine):
    """Fails when someone changes src/db/models.py without writing a migration."""
    upgrade_database(engine)
    with engine.connect() as connection:
        context = MigrationContext.configure(connection, opts={"compare_type": False})
        assert compare_metadata(context, Base.metadata) == []
