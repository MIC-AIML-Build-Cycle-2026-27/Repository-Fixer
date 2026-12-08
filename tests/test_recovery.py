from src.db.models import Run
from src.worker.recovery import recover_runs


def _add(db, status, issue_number):
    run = Run(repo_full_name="org/repo", issue_number=issue_number, status=status)
    db.add(run)
    db.commit()
    return run


def test_interrupted_runs_are_marked_failed(db_session):
    stuck = [_add(db_session, s, n) for n, s in enumerate(["analyzing", "fixing", "testing"], 1)]

    failed, requeued = recover_runs(db_session, enqueue=lambda run_id: None)

    assert (failed, requeued) == (3, 0)
    assert [db_session.get(Run, r.id).status for r in stuck] == ["failed"] * 3
    for run in stuck:
        assert db_session.get(Run, run.id).error == "The worker stopped before this run finished."


def test_queued_runs_are_requeued_in_order(db_session):
    first = _add(db_session, "queued", 1)
    second = _add(db_session, "queued", 2)
    queue: list[int] = []

    failed, requeued = recover_runs(db_session, enqueue=queue.append)

    assert (failed, requeued) == (0, 2)
    assert queue == [first.id, second.id]
    assert db_session.get(Run, first.id).status == "queued"


def test_finished_runs_are_left_alone(db_session):
    done = _add(db_session, "pr_opened", 1)
    failed_before = _add(db_session, "failed", 2)
    queue: list[int] = []

    result = recover_runs(db_session, enqueue=queue.append)

    assert result == (0, 0)
    assert queue == []
    assert db_session.get(Run, done.id).status == "pr_opened"
    assert db_session.get(Run, failed_before.id).status == "failed"


def test_nothing_to_recover(db_session):
    assert recover_runs(db_session, enqueue=lambda run_id: None) == (0, 0)
