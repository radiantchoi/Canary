"""Tests of the readings endpoints over HTTP."""

import time
from collections.abc import Iterator
from pathlib import Path
from typing import Any

import httpx2
import pytest
from fastapi.testclient import TestClient

from app.features.readings.dependencies import get_now
from app.main import app

# A multiple of 300, so that it starts a bucket of 300 seconds.
NOW = 1796275200

AUTH = {"Authorization": "Bearer secret-token"}

# The spec's request body.
EXAMPLE = {
    "device": "living-room",
    "co2_ppm": 812,
    "temperature_c": 23.4,
    "humidity_percent": 41.2,
    "rssi_dbm": -58,
    "uptime_s": 86400,
    "measured_at": 1796274300,
}


@pytest.fixture
def client(
    monkeypatch: pytest.MonkeyPatch, tmp_path: Path
) -> Iterator[TestClient]:
    """A test client whose server runs in `tmp_path` with a fixed token and time."""
    monkeypatch.delenv("CANARY_TOKEN", raising=False)
    monkeypatch.delenv("CANARY_DATABASE_PATH", raising=False)
    monkeypatch.chdir(tmp_path)
    monkeypatch.setenv("CANARY_TOKEN", "secret-token")
    monkeypatch.setenv("CANARY_DATABASE_PATH", str(tmp_path / "canary.sqlite3"))
    app.dependency_overrides[get_now] = lambda: NOW
    with TestClient(app) as test_client:
        yield test_client
    app.dependency_overrides.clear()


def post(
    client: TestClient,
    device: str,
    co2_ppm: int,
    measured_at: int,
    extra: dict[str, Any] | None = None,
) -> httpx2.Response:
    """Post one reading: `device` `co2_ppm` at `measured_at`, plus `extra` fields."""
    body: dict[str, Any] = {
        "device": device,
        "co2_ppm": co2_ppm,
        "temperature_c": 23.4,
        "humidity_percent": 41.2,
        "measured_at": measured_at,
    }
    if extra is not None:
        body.update(extra)
    return client.post("/api/readings", json=body, headers=AUTH)


def test_post_a_reading_returns_it_stored(client: TestClient) -> None:
    """The example is answered with 201 and itself, as stored."""
    response = client.post("/api/readings", json=EXAMPLE, headers=AUTH)

    assert response.status_code == 201
    assert response.json() == EXAMPLE


def test_post_without_measured_at_gets_the_servers_time(client: TestClient) -> None:
    """A reading without `measured_at` is answered with the server's time."""
    body = {key: value for key, value in EXAMPLE.items() if key != "measured_at"}

    response = client.post("/api/readings", json=body, headers=AUTH)

    assert response.status_code == 201
    assert response.json() == {**EXAMPLE, "measured_at": NOW}


def test_post_without_a_header_is_unauthorized(client: TestClient) -> None:
    """A request without the header is answered with 401."""
    response = client.post("/api/readings", json=EXAMPLE)

    assert response.status_code == 401
    assert response.json() == {"detail": "Invalid or missing token"}


def test_post_with_a_wrong_token_is_unauthorized(client: TestClient) -> None:
    """A wrong token is answered with 401, not told apart from a missing one."""
    response = client.post(
        "/api/readings", json=EXAMPLE, headers={"Authorization": "Bearer wrong-token"}
    )

    assert response.status_code == 401
    assert response.json() == {"detail": "Invalid or missing token"}


def test_a_wrong_token_is_answered_before_the_body(client: TestClient) -> None:
    """A wrong token and a wrong body together give 401, not 422."""
    response = client.post(
        "/api/readings", json={}, headers={"Authorization": "Bearer wrong-token"}
    )

    assert response.status_code == 401


@pytest.mark.parametrize(
    "body",
    [
        {key: value for key, value in EXAMPLE.items() if key != "co2_ppm"},
        {**EXAMPLE, "co2_ppm": "812"},
        {**EXAMPLE, "measured_at": int(time.time()) + 3600},
    ],
    ids=["missing co2_ppm", "co2_ppm as a string", "measured_at too far ahead"],
)
def test_post_with_an_invalid_body_is_unprocessable(
    client: TestClient, body: dict[str, Any]
) -> None:
    """A body that breaks the allowed values is answered with 422."""
    response = client.post("/api/readings", json=body, headers=AUTH)

    assert response.status_code == 422


def test_post_with_a_body_that_is_not_json_is_unprocessable(
    client: TestClient,
) -> None:
    """A body that is not JSON is answered with 422."""
    response = client.post(
        "/api/readings",
        content="not json",
        headers={**AUTH, "Content-Type": "application/json"},
    )

    assert response.status_code == 422
