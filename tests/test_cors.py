from fastapi.testclient import TestClient

from src.api.main import app
from src.config import get_settings


def test_allowed_origin_gets_a_cors_header():
    origin = get_settings().cors_origin_list[0]
    response = TestClient(app).get("/health", headers={"Origin": origin})
    assert response.headers["access-control-allow-origin"] == origin


def test_unknown_origin_gets_no_cors_header():
    response = TestClient(app).get("/health", headers={"Origin": "https://evil.example"})
    assert "access-control-allow-origin" not in response.headers


def test_cors_origin_list_splits_and_trims():
    from src.config import Settings

    settings = Settings(cors_origins=" http://a.test , http://b.test ,, ")
    assert settings.cors_origin_list == ["http://a.test", "http://b.test"]
