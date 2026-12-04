"""Tests of the simulation script."""

import json
import threading
from collections.abc import Iterator
from dataclasses import dataclass, field
from http.server import BaseHTTPRequestHandler, HTTPServer
from itertools import pairwise

import pytest

from tools.simulate import backfill_times, compute_reading, send_reading

WEEK_START = 1796188800
DAY = 86400
DEVICES = ["living-room", "bedroom"]
SEEDS = [0, 1]


def week() -> range:
    """Every 60 seconds over the week the tests look at."""
    return range(WEEK_START, WEEK_START + 7 * DAY, 60)


def test_same_inputs_give_the_same_reading() -> None:
    """A reading depends on the seed, the device, and the time alone."""
    first = compute_reading(0, "living-room", 1796274300)
    second = compute_reading(0, "living-room", 1796274300)
    assert first == second


def test_values_stay_in_their_ranges_and_types() -> None:
    """Every value stays within the range the spec gives, with its type."""
    for device in DEVICES:
        for seed in SEEDS:
            for at in week():
                reading = compute_reading(seed, device, at)
                assert reading["device"] == device
                assert type(reading["co2_ppm"]) is int
                assert type(reading["rssi_dbm"]) is int
                assert type(reading["uptime_s"]) is int
                assert type(reading["temperature_c"]) is float
                assert type(reading["humidity_percent"]) is float
                assert 400 <= reading["co2_ppm"] <= 2500
                assert 18 <= reading["temperature_c"] <= 28
                assert 30 <= reading["humidity_percent"] <= 60
                assert -80 <= reading["rssi_dbm"] <= -40
                assert reading["uptime_s"] >= 0


def test_co2_crosses_both_thresholds_within_any_day() -> None:
    """Within any 24 hours, CO2 goes above 1000 and below 800."""
    for device in DEVICES:
        for seed in SEEDS:
            for k in range(21):
                start = WEEK_START + k * 21600
                window = [
                    compute_reading(seed, device, at)["co2_ppm"]
                    for at in range(start, start + DAY, 60)
                ]
                assert max(window) > 1000
                assert min(window) < 800


def test_temperature_and_humidity_change_slowly() -> None:
    """Between two readings a minute apart, the two values move only a little."""
    for device in DEVICES:
        for at in week():
            before = compute_reading(0, device, at)
            after = compute_reading(0, device, at + 60)
            assert abs(after["temperature_c"] - before["temperature_c"]) <= 0.1
            assert abs(after["humidity_percent"] - before["humidity_percent"]) <= 0.5


def test_uptime_grows_with_time() -> None:
    """Uptime grows by the time that passed between two readings."""
    before = compute_reading(0, "living-room", 1796274300)
    after = compute_reading(0, "living-room", 1796274300 + 60)
    assert after["uptime_s"] - before["uptime_s"] == 60


def test_seed_and_device_change_the_readings() -> None:
    """Another seed or another device gives other CO2 values."""
    first_day = range(WEEK_START, WEEK_START + DAY, 60)
    assert any(
        compute_reading(0, "living-room", at)["co2_ppm"]
        != compute_reading(1, "living-room", at)["co2_ppm"]
        for at in first_day
    )
    assert any(
        compute_reading(0, "living-room", at)["co2_ppm"]
        != compute_reading(0, "bedroom", at)["co2_ppm"]
        for at in first_day
    )


def test_backfill_times_cover_the_days_up_to_now() -> None:
    """Backfill starts the given days ago and steps by the interval up to now."""
    times = backfill_times(1796275200, 1, 3600)
    assert len(times) == 25
    assert times[0] == 1796188800
    assert times[-1] == 1796275200
    assert all(later - earlier == 3600 for earlier, later in pairwise(times))


def test_backfill_times_stop_before_now_when_the_interval_does_not_divide() -> None:
    """The last time is the last one that is not after now."""
    times = backfill_times(1796275200, 1, 7000)
    assert len(times) == 13
    assert times[0] == 1796188800
    assert times[-1] == 1796272800


def test_backfill_times_of_a_week_every_minute() -> None:
    """A week every minute has one time per minute, plus now."""
    assert len(backfill_times(1796275200, 7, 60)) == 7 * 1440 + 1


@dataclass
class RecordedRequest:
    """What the test server saw of one request."""

    method: str
    path: str
    headers: dict[str, str]
    body: bytes


@dataclass
class FakeServer:
    """A server in a thread that records requests and gives a set answer."""

    url: str
    status: int = 201
    answer: str = "{}"
    requests: list[RecordedRequest] = field(default_factory=list)


@pytest.fixture
def fake_server() -> Iterator[FakeServer]:
    """Runs a recording HTTP server on a free local port."""
    httpd = HTTPServer(("127.0.0.1", 0), BaseHTTPRequestHandler)
    server = FakeServer(url=f"http://127.0.0.1:{httpd.server_port}")

    class Handler(BaseHTTPRequestHandler):
        def do_POST(self) -> None:
            length = int(self.headers["Content-Length"])
            server.requests.append(
                RecordedRequest(
                    method=self.command,
                    path=self.path,
                    headers=dict(self.headers),
                    body=self.rfile.read(length),
                )
            )
            answer = server.answer.encode()
            self.send_response(server.status)
            self.send_header("Content-Length", str(len(answer)))
            self.end_headers()
            self.wfile.write(answer)

        def log_message(self, format: str, *args: object) -> None:
            """Keeps the test output quiet."""

    httpd.RequestHandlerClass = Handler
    thread = threading.Thread(target=httpd.serve_forever, daemon=True)
    thread.start()
    yield server
    httpd.shutdown()
    httpd.server_close()
    thread.join()


def test_send_reading_posts_json_with_the_token(fake_server: FakeServer) -> None:
    """A reading goes as a JSON POST with the bearer token, and the answer returns."""
    fake_server.answer = '{"ok": true}'
    body: dict[str, object] = {"device": "living-room", "co2_ppm": 812}

    result = send_reading(fake_server.url, "secret-token", body)

    assert result == (201, '{"ok": true}')
    [request] = fake_server.requests
    assert request.method == "POST"
    assert request.path == "/api/readings"
    assert request.headers["Authorization"] == "Bearer secret-token"
    assert request.headers["Content-Type"] == "application/json"
    assert json.loads(request.body) == body


def test_send_reading_returns_an_error_status(fake_server: FakeServer) -> None:
    """An error status comes back as a result, not as an exception."""
    fake_server.status = 422
    fake_server.answer = '{"detail": "bad"}'

    result = send_reading(fake_server.url, "secret-token", {"device": "bedroom"})

    assert result == (422, '{"detail": "bad"}')
