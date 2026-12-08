"""The failure reason, branch and updated_at that the worker stores on each run."""

import shutil

import pytest

from src.db.models import Run
from src.worker import worker
from src.worker.llm import FakeLLMClient

# Reuse the fixtures and fakes from test_worker.py (a local bare repo instead of GitHub, and a
# fake sandbox instead of Docker). The two imported fixtures apply to every test in this file.
from tests.test_worker import (  # noqa: F401
    NEW_FAILURE,
    PASS,
    BrokenLLM,
    FakeGitHub,
    Result,
    _add_run,
    remote,
    sandbox,
)

pytestmark = pytest.mark.skipif(shutil.which("git") is None, reason="git not installed")


def test_a_successful_run_records_its_branch_and_no_error(db_session):
    run = _add_run(db_session)

    worker.process_run(run.id, db_session, FakeLLMClient(), github=FakeGitHub())

    refreshed = db_session.get(Run, run.id)
    assert refreshed.status == "pr_opened"
    assert refreshed.branch == f"fix/issue-5-run-{run.id}"
    assert refreshed.error is None


def test_running_out_of_attempts_records_why(db_session, sandbox):  # noqa: F811
    sandbox.results = [PASS, NEW_FAILURE]
    run = _add_run(db_session)

    worker.process_run(run.id, db_session, FakeLLMClient(), github=FakeGitHub())

    refreshed = db_session.get(Run, run.id)
    assert refreshed.status == "failed"
    assert refreshed.error == f"No patch passed the tests in {worker.MAX_ATTEMPTS} attempts."
    assert refreshed.branch == f"fix/issue-5-run-{run.id}"  # the branch that was tried


def test_a_baseline_that_cannot_run_records_why(db_session, sandbox):  # noqa: F811
    sandbox.results = [Result(passed=False, output="Tests timed out after 300s")]
    run = _add_run(db_session)

    worker.process_run(run.id, db_session, FakeLLMClient(), github=FakeGitHub())

    assert "could not be run" in db_session.get(Run, run.id).error


def test_an_unexpected_crash_stores_only_the_exception_type(db_session):
    run = _add_run(db_session)

    worker.process_run(run.id, db_session, BrokenLLM(), github=FakeGitHub())

    refreshed = db_session.get(Run, run.id)
    assert refreshed.status == "failed"
    assert refreshed.error == "Internal error (RuntimeError). See the worker log."
    assert "exploded" not in refreshed.error  # the details stay in the log


def test_a_very_long_reason_is_cut_to_fit_the_column(db_session, monkeypatch):
    def too_chatty(*args, **kwargs):
        raise worker.FixFailed("x" * 2000)

    monkeypatch.setattr(worker, "find_fix", too_chatty)
    run = _add_run(db_session)

    worker.process_run(run.id, db_session, FakeLLMClient(), github=FakeGitHub())

    error = db_session.get(Run, run.id).error
    assert len(error) == worker.MAX_ERROR_CHARS
    assert error.endswith("...")


def test_updated_at_moves_when_the_run_changes(db_session):
    run = _add_run(db_session)
    before = run.updated_at

    worker.process_run(run.id, db_session, FakeLLMClient(), github=FakeGitHub())

    assert db_session.get(Run, run.id).updated_at > before
