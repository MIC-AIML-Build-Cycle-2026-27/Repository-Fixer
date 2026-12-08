import hashlib
import hmac
import json

from src.api.main import app
from src.api.webhook import verify_signature
from src.config import Settings, get_settings
from src.db.models import Run
from tests.conftest import TRIGGER_LABEL, WEBHOOK_SECRET


def _sign(body: bytes) -> str:
    return "sha256=" + hmac.new(WEBHOOK_SECRET.encode(), body, hashlib.sha256).hexdigest()


def _post_raw(client, event: str, body: bytes):
    return client.post(
        "/webhook/github",
        content=body,
        headers={"X-GitHub-Event": event, "X-Hub-Signature-256": _sign(body)},
    )


def _post(client, event: str, payload: dict):
    return _post_raw(client, event, json.dumps(payload).encode())


def _issue_event(action: str, label: str | None = None, number: int = 7) -> dict:
    payload = {
        "action": action,
        "issue": {"number": number, "title": "Bug", "body": "It breaks"},
        "repository": {"full_name": "org/repo"},
    }
    if label is not None:
        payload["label"] = {"name": label}
    return payload


def _use_blank_trigger_label():
    app.dependency_overrides[get_settings] = lambda: Settings(
        github_webhook_secret=WEBHOOK_SECRET, trigger_label=""
    )


# ---- signature, ping ---------------------------------------------------------------------


def test_verify_signature_accepts_valid_and_rejects_invalid():
    body = b'{"a": 1}'
    assert verify_signature(WEBHOOK_SECRET, body, _sign(body))
    assert not verify_signature(WEBHOOK_SECRET, body, "sha256=wrong")
    assert not verify_signature(WEBHOOK_SECRET, body, None)
    assert not verify_signature("", body, _sign(body))


def test_ping_with_valid_signature(client):
    response = _post(client, "ping", {})
    assert response.status_code == 202
    assert response.json() == {"message": "pong"}


def test_bad_signature_is_rejected(client):
    response = client.post(
        "/webhook/github",
        content=b"{}",
        headers={"X-GitHub-Event": "ping", "X-Hub-Signature-256": "sha256=bad"},
    )
    assert response.status_code == 401


# ---- which events start a run ------------------------------------------------------------


def test_adding_the_trigger_label_creates_a_run_and_queues_it(client, db_session, enqueued):
    response = _post(client, "issues", _issue_event("labeled", TRIGGER_LABEL))

    assert response.status_code == 202
    run_id = response.json()["run_id"]
    assert enqueued == [run_id]
    run = db_session.get(Run, run_id)
    assert run.repo_full_name == "org/repo"
    assert run.issue_number == 7
    assert run.status == "queued"


def test_label_match_ignores_case(client, enqueued):
    response = _post(client, "issues", _issue_event("labeled", TRIGGER_LABEL.upper()))
    assert response.json()["accepted"] is True
    assert len(enqueued) == 1


def test_opened_is_ignored_when_a_trigger_label_is_set(client, db_session, enqueued):
    response = _post(client, "issues", _issue_event("opened"))
    assert response.json()["ignored"] is True
    assert enqueued == []
    assert db_session.get(Run, 1) is None


def test_other_labels_are_ignored(client, enqueued):
    response = _post(client, "issues", _issue_event("labeled", "bug"))
    assert response.json()["ignored"] is True
    assert enqueued == []


def test_without_a_trigger_label_opened_starts_a_run(client, enqueued):
    _use_blank_trigger_label()
    response = _post(client, "issues", _issue_event("opened"))
    assert response.json()["accepted"] is True
    assert len(enqueued) == 1


def test_without_a_trigger_label_labeled_is_ignored(client, enqueued):
    _use_blank_trigger_label()
    response = _post(client, "issues", _issue_event("labeled", "bug"))
    assert response.json()["ignored"] is True
    assert enqueued == []


def test_other_events_are_ignored(client, enqueued):
    response = _post(client, "push", {})
    assert response.json()["ignored"] is True
    assert enqueued == []


# ---- duplicates --------------------------------------------------------------------------


def test_an_issue_with_an_active_run_does_not_start_another(client, enqueued):
    first = _post(client, "issues", _issue_event("labeled", TRIGGER_LABEL)).json()
    second = _post(client, "issues", _issue_event("labeled", TRIGGER_LABEL)).json()

    assert first["accepted"] is True
    assert second == {"ignored": True, "reason": "already_active", "run_id": first["run_id"]}
    assert enqueued == [first["run_id"]]


def test_a_finished_run_does_not_block_a_new_one(client, db_session, enqueued):
    first = _post(client, "issues", _issue_event("labeled", TRIGGER_LABEL)).json()
    db_session.get(Run, first["run_id"]).status = "failed"
    db_session.commit()

    second = _post(client, "issues", _issue_event("labeled", TRIGGER_LABEL)).json()

    assert second["accepted"] is True
    assert second["run_id"] != first["run_id"]
    assert len(enqueued) == 2


def test_a_different_issue_is_not_blocked(client, enqueued):
    _post(client, "issues", _issue_event("labeled", TRIGGER_LABEL, number=1))
    other = _post(client, "issues", _issue_event("labeled", TRIGGER_LABEL, number=2)).json()
    assert other["accepted"] is True
    assert len(enqueued) == 2


# ---- bad input ---------------------------------------------------------------------------


def test_invalid_json_returns_400(client):
    assert _post_raw(client, "issues", b"this is not json").status_code == 400


def test_json_that_is_not_an_object_returns_400(client):
    assert _post_raw(client, "issues", b"[1, 2, 3]").status_code == 400


def test_missing_repository_returns_400(client):
    payload = _issue_event("labeled", TRIGGER_LABEL)
    del payload["repository"]
    assert _post(client, "issues", payload).status_code == 400


def test_non_integer_issue_number_returns_400(client):
    payload = _issue_event("labeled", TRIGGER_LABEL)
    payload["issue"]["number"] = "7"
    assert _post(client, "issues", payload).status_code == 400


# ---- queue failure -----------------------------------------------------------------------


def test_queue_failure_marks_run_failed(client, db_session, monkeypatch):
    def broken_enqueue(run_id):
        raise ConnectionError("valkey is down")

    monkeypatch.setattr("src.api.webhook.enqueue_run", broken_enqueue)

    response = _post(client, "issues", _issue_event("labeled", TRIGGER_LABEL))

    assert response.status_code == 503
    run = db_session.get(Run, 1)
    assert run.status == "failed"
    assert run.error == "Could not queue the run."
