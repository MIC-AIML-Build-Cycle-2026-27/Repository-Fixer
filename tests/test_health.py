from fastapi.testclient import TestClient

from src.api.main import app

client = TestClient(app)


class _FakeConnection:
    def __enter__(self):
        return self

    def __exit__(self, *exc_info):
        return False

    def execute(self, statement):
        return None


class _FakeEngine:
    def connect(self):
        return _FakeConnection()


class _BrokenEngine:
    def connect(self):
        raise ConnectionError("password=hunter2 host=db.internal")


class _FakeValkey:
    def ping(self):
        return True


class _BrokenValkey:
    def ping(self):
        raise ConnectionError("valkey.internal refused the connection")


def test_health_returns_ok():
    response = client.get("/health")
    assert response.status_code == 200
    assert response.json() == {"status": "ok"}


def test_health_deps_ok_when_everything_is_up(monkeypatch):
    monkeypatch.setattr("src.api.health.get_engine", lambda: _FakeEngine())
    monkeypatch.setattr("src.api.health.get_valkey", lambda: _FakeValkey())

    response = client.get("/health/deps")

    assert response.status_code == 200
    assert response.json() == {"postgres": "ok", "valkey": "ok"}


def test_health_deps_returns_503_when_postgres_is_down(monkeypatch):
    monkeypatch.setattr("src.api.health.get_engine", lambda: _BrokenEngine())
    monkeypatch.setattr("src.api.health.get_valkey", lambda: _FakeValkey())

    response = client.get("/health/deps")

    assert response.status_code == 503
    assert response.json() == {"postgres": "error: ConnectionError", "valkey": "ok"}


def test_health_deps_returns_503_when_valkey_is_down(monkeypatch):
    monkeypatch.setattr("src.api.health.get_engine", lambda: _FakeEngine())
    monkeypatch.setattr("src.api.health.get_valkey", lambda: _BrokenValkey())

    response = client.get("/health/deps")

    assert response.status_code == 503
    assert response.json()["valkey"] == "error: ConnectionError"


def test_health_deps_does_not_leak_error_details(monkeypatch):
    monkeypatch.setattr("src.api.health.get_engine", lambda: _BrokenEngine())
    monkeypatch.setattr("src.api.health.get_valkey", lambda: _BrokenValkey())

    body = client.get("/health/deps").text

    assert "hunter2" not in body
    assert "db.internal" not in body
    assert "valkey.internal" not in body
