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


def test_get_devices_without_readings_is_empty(client: TestClient) -> None:
    """With no readings, the list of devices is empty; reading needs no token."""
    response = client.get("/api/devices")

    assert response.status_code == 200
    assert response.json() == []


def test_get_devices_gives_each_devices_state(client: TestClient) -> None:
    """Each device is answered with its verdict, staleness, accuracy, and latest."""
    post(client, "living-room", 1200, NOW - 300)
    post(
        client,
        "living-room",
        1042,
        NOW - 240,
        {"rssi_dbm": -58, "uptime_s": 86400},
    )

    response = client.get("/api/devices")

    assert response.status_code == 200
    assert response.json() == [
        {
            "device": "living-room",
            "ventilation_needed": True,
            "stale": False,
            "outside_accuracy_range": [],
            "latest": {
                "device": "living-room",
                "co2_ppm": 1042,
                "temperature_c": 23.4,
                "humidity_percent": 41.2,
                "rssi_dbm": -58,
                "uptime_s": 86400,
                "measured_at": NOW - 240,
            },
        }
    ]


def test_get_devices_orders_by_device_and_marks_stale_and_inaccurate(
    client: TestClient,
) -> None:
    """Devices come in order of name; stale and outside-range values are marked."""
    post(client, "living-room", 812, NOW - 601)
    post(client, "bedroom", 380, NOW - 60)

    response = client.get("/api/devices")

    assert response.status_code == 200
    assert response.json() == [
        {
            "device": "bedroom",
            "ventilation_needed": False,
            "stale": False,
            "outside_accuracy_range": ["co2_ppm"],
            "latest": {
                "device": "bedroom",
                "co2_ppm": 380,
                "temperature_c": 23.4,
                "humidity_percent": 41.2,
                "rssi_dbm": None,
                "uptime_s": None,
                "measured_at": NOW - 60,
            },
        },
        {
            "device": "living-room",
            "ventilation_needed": False,
            "stale": True,
            "outside_accuracy_range": [],
            "latest": {
                "device": "living-room",
                "co2_ppm": 812,
                "temperature_c": 23.4,
                "humidity_percent": 41.2,
                "rssi_dbm": None,
                "uptime_s": None,
                "measured_at": NOW - 601,
            },
        },
    ]


def test_a_rejected_reading_is_not_stored(client: TestClient) -> None:
    """After the failing requests of the posting tests, no device has a reading."""
    client.post("/api/readings", json=EXAMPLE)
    client.post(
        "/api/readings", json={}, headers={"Authorization": "Bearer wrong-token"}
    )
    client.post(
        "/api/readings",
        json={key: value for key, value in EXAMPLE.items() if key != "co2_ppm"},
        headers=AUTH,
    )
    client.post("/api/readings", json={**EXAMPLE, "co2_ppm": "812"}, headers=AUTH)
    client.post(
        "/api/readings",
        json={**EXAMPLE, "measured_at": int(time.time()) + 3600},
        headers=AUTH,
    )
    client.post(
        "/api/readings",
        content="not json",
        headers={**AUTH, "Content-Type": "application/json"},
    )

    response = client.get("/api/devices")

    assert response.status_code == 200
    assert response.json() == []


@pytest.fixture
def averages_set(client: TestClient) -> TestClient:
    """Post the readings of the service's averages scenario."""
    post(
        client,
        "living-room",
        800,
        NOW - 600,
        {"temperature_c": 20.0, "humidity_percent": 40.0},
    )
    post(
        client,
        "living-room",
        900,
        NOW - 540,
        {"temperature_c": 22.0, "humidity_percent": 42.0},
    )
    post(
        client,
        "living-room",
        1000,
        NOW - 300,
        {"temperature_c": 24.0, "humidity_percent": 50.0},
    )
    post(client, "bedroom", 2000, NOW - 600)
    return client


def test_get_averages_per_bucket(averages_set: TestClient) -> None:
    """The device's readings in the range are averaged per bucket of time."""
    response = averages_set.get(
        f"/api/devices/living-room/averages?from={NOW - 600}&to={NOW}&bucket_s=300"
    )

    assert response.status_code == 200
    assert response.json() == {
        "device": "living-room",
        "bucket_s": 300,
        "points": [
            {
                "start": NOW - 600,
                "co2_ppm_avg": 850.0,
                "temperature_c_avg": 21.0,
                "humidity_percent_avg": 41.0,
                "count": 2,
            },
            {
                "start": NOW - 300,
                "co2_ppm_avg": 1000.0,
                "temperature_c_avg": 24.0,
                "humidity_percent_avg": 50.0,
                "count": 1,
            },
        ],
    }


def test_get_averages_of_a_device_without_readings(averages_set: TestClient) -> None:
    """A device name that was never stored gives no points, not an error."""
    response = averages_set.get(
        f"/api/devices/kitchen/averages?from={NOW - 600}&to={NOW}&bucket_s=300"
    )

    assert response.status_code == 200
    assert response.json() == {"device": "kitchen", "bucket_s": 300, "points": []}


@pytest.mark.parametrize(
    "url",
    [
        f"/api/devices/living-room/averages?from={NOW - 600}&to={NOW}",
        f"/api/devices/living-room/averages?from={NOW - 600}&to={NOW}&bucket_s=59",
        f"/api/devices/living-room/averages?from={NOW}&to={NOW}&bucket_s=300",
        "/api/devices/living-room/averages?from=0&to=150001&bucket_s=300",
        f"/api/devices/living-room/averages?from=-1&to={NOW}&bucket_s=300",
        f"/api/devices/living-room/averages?from=abc&to={NOW}&bucket_s=300",
        "/api/devices/Living-Room/averages?from=0&to=600&bucket_s=300",
        f"/api/devices/{'a' * 33}/averages?from=0&to=600&bucket_s=300",
    ],
    ids=[
        "no bucket_s",
        "bucket_s below 60",
        "from equal to to",
        "more than 500 buckets",
        "negative from",
        "from not a number",
        "device with an uppercase letter",
        "device longer than 32 characters",
    ],
)
def test_get_averages_with_invalid_parameters_is_unprocessable(
    client: TestClient, url: str
) -> None:
    """A missing or invalid parameter, or an invalid device name, gives 422."""
    response = client.get(url)

    assert response.status_code == 422
