"""Clean up after a crash or a stop. Runs once, when the worker starts.

Why: a job is taken off the queue before it is processed. If the worker dies mid-run
(crash, Ctrl+C, power cut), the run stays in analyzing/fixing/testing forever, and a run
whose queue entry was lost stays 'queued' forever.

This assumes ONE worker. With several workers, a restarting worker would mark runs that
another worker is still processing as failed.
"""

import logging
from collections.abc import Callable

from sqlalchemy import select
from sqlalchemy.orm import Session

from src.db.models import Run
from src.jobs import enqueue_run
from src.schemas import RunStatus

log = logging.getLogger(__name__)

IN_PROGRESS = (
    RunStatus.ANALYZING.value,
    RunStatus.FIXING.value,
    RunStatus.TESTING.value,
)


def recover_runs(
    db: Session, enqueue: Callable[[int], None] = enqueue_run
) -> tuple[int, int]:
    """Mark interrupted runs as failed and re-queue runs that are still waiting.

    Returns (runs marked failed, runs re-queued). Re-queuing a run that is already in the
    queue is harmless: the worker skips any run that is no longer 'queued'.
    """
    stuck = list(db.scalars(select(Run).where(Run.status.in_(IN_PROGRESS)).order_by(Run.id)))
    for run in stuck:
        log.warning("Run %s was left in '%s'. Marking it failed.", run.id, run.status)
        run.status = RunStatus.FAILED.value
        run.error = "The worker stopped before this run finished."
    db.commit()

    waiting = list(
        db.scalars(select(Run).where(Run.status == RunStatus.QUEUED.value).order_by(Run.id))
    )
    for run in waiting:
        log.info("Run %s is still queued. Re-queuing it.", run.id)
        enqueue(run.id)

    return len(stuck), len(waiting)
