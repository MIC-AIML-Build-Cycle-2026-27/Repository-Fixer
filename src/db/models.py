"""Database tables.

Changing a table? Update it here, then create a migration:
    alembic revision --autogenerate -m "describe the change"
Check the new file in src/db/migrations/versions/, then run: python -m src.db.init_db
A test fails if this file and the migrations disagree.
"""

from datetime import datetime, timezone

from sqlalchemy import DateTime, String
from sqlalchemy.orm import DeclarativeBase, Mapped, mapped_column

from src.schemas import RunStatus


class Base(DeclarativeBase):
    pass


def _utcnow() -> datetime:
    return datetime.now(timezone.utc)


class Run(Base):
    """One attempt to fix one GitHub issue."""

    __tablename__ = "runs"

    id: Mapped[int] = mapped_column(primary_key=True)
    repo_full_name: Mapped[str] = mapped_column(String(255))
    issue_number: Mapped[int]
    status: Mapped[str] = mapped_column(String(32), default=RunStatus.QUEUED.value)
    attempts: Mapped[int] = mapped_column(default=0)
    pr_url: Mapped[str | None] = mapped_column(String(500), default=None)
    # Why the run failed, in one short sentence that is safe to show on a dashboard.
    # Technical details (exception text) stay in the worker log.
    error: Mapped[str | None] = mapped_column(String(500), default=None)
    # The branch the fix was (or would have been) pushed to, e.g. fix/issue-5-run-3.
    branch: Mapped[str | None] = mapped_column(String(255), default=None)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=_utcnow)
    # Changes whenever the run changes (status, attempts, ...), so the dashboard can sort by it.
    updated_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), default=_utcnow, onupdate=_utcnow
    )
