"""GitHub webhook receiver."""

import hashlib
import hmac
import json
import logging

from fastapi import APIRouter, Depends, Header, HTTPException, Request
from sqlalchemy import select
from sqlalchemy.orm import Session

from src.config import Settings, get_settings
from src.db.models import Run
from src.db.session import get_db
from src.jobs import enqueue_run
from src.schemas import RunStatus

router = APIRouter(tags=["webhook"])

log = logging.getLogger(__name__)

# A run in one of these states is still being worked on, so the same issue must not start
# another one.
ACTIVE_STATUSES = (
    RunStatus.QUEUED.value,
    RunStatus.ANALYZING.value,
    RunStatus.FIXING.value,
    RunStatus.TESTING.value,
)


def verify_signature(secret: str, body: bytes, signature_header: str | None) -> bool:
    """Check GitHub's X-Hub-Signature-256 header against our shared secret."""
    if not secret or not signature_header:
        return False
    expected = "sha256=" + hmac.new(secret.encode(), body, hashlib.sha256).hexdigest()
    return hmac.compare_digest(expected, signature_header)


def should_start_run(settings: Settings, action: str | None, payload: dict) -> bool:
    """Decide whether this `issues` event should start a run.

    With a trigger label configured, only adding that label starts a run. Without one, only
    opening an issue does. Never both: GitHub sends `opened` AND `labeled` for an issue that
    is created with labels, which used to start two runs.
    """
    label = settings.trigger_label.strip().lower()
    if not label:
        return action == "opened"
    added = payload.get("label")
    name = added.get("name") if isinstance(added, dict) else None
    return action == "labeled" and isinstance(name, str) and name.strip().lower() == label


@router.post("/webhook/github", status_code=202)
async def github_webhook(
    request: Request,
    x_github_event: str | None = Header(default=None),
    x_hub_signature_256: str | None = Header(default=None),
    settings: Settings = Depends(get_settings),
    db: Session = Depends(get_db),
) -> dict:
    body = await request.body()

    if not verify_signature(settings.github_webhook_secret, body, x_hub_signature_256):
        log.warning("Rejected webhook event=%r: invalid signature", x_github_event)
        raise HTTPException(status_code=401, detail="Invalid signature")

    if x_github_event == "ping":
        return {"message": "pong"}

    if x_github_event == "issues":
        try:
            payload = json.loads(body)
        except json.JSONDecodeError as exc:
            raise HTTPException(status_code=400, detail="Invalid JSON") from exc
        if not isinstance(payload, dict):
            raise HTTPException(status_code=400, detail="Invalid issues payload")

        action = payload.get("action")
        if not should_start_run(settings, action, payload):
            log.info("Ignoring issues action=%r", action)
            return {"ignored": True, "event": x_github_event}

        repository = payload.get("repository")
        issue = payload.get("issue")
        repo = repository.get("full_name") if isinstance(repository, dict) else None
        num = issue.get("number") if isinstance(issue, dict) else None
        if not repo or not isinstance(num, int) or isinstance(num, bool):
            raise HTTPException(status_code=400, detail="Invalid issues payload")

        active = db.scalar(
            select(Run)
            .where(
                Run.repo_full_name == repo,
                Run.issue_number == num,
                Run.status.in_(ACTIVE_STATUSES),
            )
            .limit(1)
        )
        if active is not None:
            log.info("Issue %s#%s already has active run %s", repo, num, active.id)
            return {"ignored": True, "reason": "already_active", "run_id": active.id}

        run = Run(repo_full_name=repo, issue_number=num)
        db.add(run)
        db.commit()
        db.refresh(run)

        try:
            enqueue_run(run.id)
        except Exception as exc:
            log.exception("Failed to queue run %s", run.id)
            run.status = RunStatus.FAILED.value
            run.error = "Could not queue the run."
            try:
                db.commit()
            except Exception:
                log.exception("Failed to mark run %s as failed", run.id)
                db.rollback()
            raise HTTPException(status_code=503, detail="Could not queue the run") from exc

        return {"accepted": True, "run_id": run.id}

    log.info("Ignoring event=%r", x_github_event)
    return {"ignored": True, "event": x_github_event}
