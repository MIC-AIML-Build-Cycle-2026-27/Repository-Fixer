import logging

from fastapi import APIRouter
from fastapi.responses import JSONResponse
from sqlalchemy import text

from src.db.session import get_engine
from src.jobs import get_valkey

router = APIRouter(tags=["health"])

log = logging.getLogger(__name__)


@router.get("/health")
def health() -> dict:
    """Liveness check. Does not touch any external service."""
    return {"status": "ok"}


@router.get("/health/deps")
def health_deps() -> JSONResponse:
    """Checks that PostgreSQL and Valkey are reachable.

    Returns 503 when one is down, so monitors and Docker healthchecks can rely on the status
    code. The response names only the exception type: the details (hosts, ports, passwords)
    go to the log, because this endpoint is public.
    """
    result = {}

    try:
        with get_engine().connect() as conn:
            conn.execute(text("SELECT 1"))
        result["postgres"] = "ok"
    except Exception as exc:
        log.exception("Postgres health check failed")
        result["postgres"] = f"error: {type(exc).__name__}"

    try:
        get_valkey().ping()
        result["valkey"] = "ok"
    except Exception as exc:
        log.exception("Valkey health check failed")
        result["valkey"] = f"error: {type(exc).__name__}"

    healthy = all(value == "ok" for value in result.values())
    return JSONResponse(content=result, status_code=200 if healthy else 503)
