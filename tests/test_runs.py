from src.db.models import Run


def test_get_run_returns_summary(client, db_session):
    db_session.add(Run(repo_full_name="org/repo", issue_number=3))
    db_session.commit()

    response = client.get("/runs/1")

    assert response.status_code == 200
    body = response.json()
    assert body["id"] == 1
    assert body["repo_full_name"] == "org/repo"
    assert body["issue_number"] == 3
    assert body["status"] == "queued"
    assert body["pr_url"] is None


def test_get_unknown_run_is_404(client):
    assert client.get("/runs/999").status_code == 404


def test_list_runs_newest_first(client, db_session):
    db_session.add_all(
        [Run(repo_full_name="a/b", issue_number=1), Run(repo_full_name="a/b", issue_number=2)]
    )
    db_session.commit()

    response = client.get("/runs")

    assert response.status_code == 200
    assert [r["issue_number"] for r in response.json()] == [2, 1]


def test_list_runs_respects_limit(client, db_session):
    db_session.add_all([Run(repo_full_name="a/b", issue_number=n) for n in range(1, 6)])
    db_session.commit()

    response = client.get("/runs?limit=2")

    assert [r["issue_number"] for r in response.json()] == [5, 4]


def test_list_runs_rejects_a_bad_limit(client):
    assert client.get("/runs?limit=0").status_code == 422
    assert client.get("/runs?limit=-5").status_code == 422
    assert client.get("/runs?limit=201").status_code == 422
    assert client.get("/runs?limit=abc").status_code == 422


def test_run_details_are_in_the_response(client, db_session):
    db_session.add(
        Run(
            repo_full_name="org/repo",
            issue_number=3,
            status="failed",
            error="No patch passed the tests in 3 attempts.",
            branch="fix/issue-3-run-1",
        )
    )
    db_session.commit()

    body = client.get("/runs/1").json()

    assert body["error"] == "No patch passed the tests in 3 attempts."
    assert body["branch"] == "fix/issue-3-run-1"
    assert body["updated_at"]  # always present
    assert body["created_at"]


def test_a_run_without_problems_has_no_error_or_branch_yet(client, db_session):
    db_session.add(Run(repo_full_name="org/repo", issue_number=4))
    db_session.commit()

    body = client.get("/runs/1").json()

    assert body["error"] is None
    assert body["branch"] is None
