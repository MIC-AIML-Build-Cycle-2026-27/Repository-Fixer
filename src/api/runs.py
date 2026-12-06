"""Read endpoints for runs. The frontend team uses these."""

from fastapi import APIRouter, Depends, HTTPException, Query
from sqlalchemy import select
from sqlalchemy.orm import Session

from src.db.models import Run
from src.db.session import get_db
from src.schemas import RunSummary

router = APIRouter(tags=["runs"])


@router.get("/runs", response_model=list[RunSummary])
def list_runs(limit: int = Query(50, ge=1, le=200), db: Session = Depends(get_db)):
    """Most recent runs first. `limit` must be between 1 and 200."""
    stmt = select(Run).order_by(Run.id.desc()).limit(limit)
    return list(db.scalars(stmt))


@router.get("/runs/{run_id}", response_model=RunSummary)
def get_run(run_id: int, db: Session = Depends(get_db)):
    run = db.get(Run, run_id)
    if run is None:
        raise HTTPException(status_code=404, detail="Run not found")
    return run
