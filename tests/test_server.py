import json

import httpx
import pytest
from fastapi.testclient import TestClient

from graft.cache import MemoryCache
from graft.server import app as server

from .fakes import handler


@pytest.fixture
def client(monkeypatch):
    monkeypatch.setenv("ALLOWED_ORIGINS", "https://graft.example")
    monkeypatch.setenv("REVIEWS_PER_HOUR", "3")
    monkeypatch.delenv("DATABASE_URL", raising=False)
    calls: list[str] = []
    app = server.create_app(MemoryCache(), httpx.MockTransport(handler(calls)))
    with TestClient(app) as test_client:
        yield test_client


def events(response):
    return [json.loads(line) for line in response.text.splitlines()]


def test_review_streams_progress_then_report(client, fixture_text):
    body = {
        "base": {"name": "package-lock.json", "text": fixture_text("npm-base.json")},
        "head": {"name": "package-lock.json", "text": fixture_text("npm-head.json")},
    }
    response = client.post("/api/reviews", json=body)
    assert response.status_code == 200
    assert response.headers["content-type"] == "application/x-ndjson"
    stream = events(response)
    assert stream[0]["type"] == "progress"
    assert stream[-1]["type"] == "report"
    report = stream[-1]["report"]
    color = next(c for c in report["changes"] if c["name"] == "color-fmt")
    assert color["cells"]["script"] == "fired"  # the server runs the same review as the CLI


def test_bad_lockfile_is_an_error_event(client):
    response = client.post("/api/reviews", json={"head": {"name": "x", "text": "hello"}})
    assert events(response) == [
        {
            "type": "error",
            "message": "Graft couldn't tell what kind of lockfile this is. It reads "
            "package-lock.json, pnpm-lock.yaml and Yarn classic yarn.lock.",
        }
    ]


@pytest.mark.parametrize("body", [b"not json", b'{"head": 5}', b'{"base": null}', b"[]"])
def test_malformed_requests_get_400(client, body):
    response = client.post(
        "/api/reviews", content=body, headers={"content-type": "application/json"}
    )
    assert response.status_code == 400


def test_oversized_lockfile_is_refused_before_parsing(client, monkeypatch):
    monkeypatch.setattr(server, "MAX_FILE_BYTES", 100)
    monkeypatch.setattr(server, "MAX_BODY_BYTES", 10_000)
    response = client.post("/api/reviews", json={"head": {"name": "x", "text": "a" * 200}})
    assert response.status_code == 413
    response = client.post("/api/reviews", content=b"x" * 20_000)
    assert response.status_code == 413


def test_rate_limit_uses_the_address_the_proxy_saw(client):
    def post(forwarded):
        return client.post(
            "/api/reviews",
            json={"head": {"name": "x", "text": "hi"}},
            headers={"x-forwarded-for": forwarded},
        )

    for _ in range(3):
        assert post("1.1.1.1, 9.9.9.9").status_code == 200
    # A client can't dodge the limit by forging the first entry.
    limited = post("2.2.2.2, 9.9.9.9")
    assert limited.status_code == 429
    assert int(limited.headers["retry-after"]) > 0
    assert post("1.1.1.1, 8.8.8.8").status_code == 200


def test_cors_only_for_configured_origin(client):
    ok = client.options(
        "/api/reviews",
        headers={"origin": "https://graft.example", "access-control-request-method": "POST"},
    )
    assert ok.headers.get("access-control-allow-origin") == "https://graft.example"
    other = client.options(
        "/api/reviews",
        headers={"origin": "https://evil.example", "access-control-request-method": "POST"},
    )
    assert "access-control-allow-origin" not in other.headers


def test_health(client):
    assert client.get("/api/health").json()["cache"] == "MemoryCache"
    assert client.get("/docs").status_code == 404
