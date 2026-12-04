"""Tests of the simulation script."""

import json
import threading
from collections.abc import Iterator
from dataclasses import dataclass, field
from http.server import BaseHTTPRequestHandler, HTTPServer
from itertools import pairwise

import pytest

from tools.simulate import backfill_times, compute_reading, main, send_reading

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


NOW = 1796275200
TOKEN = {"CANARY_TOKEN": "secret-token"}


@dataclass
class FakeSend:
    """Records each reading the command sends, and answers with a set result."""

    result: tuple[int, str] = (201, "{}")
    calls: list[tuple[str, str, dict[str, object]]] = field(default_factory=list)

    def __call__(
        self, url: str, token: str, body: dict[str, object]
    ) -> tuple[int, str]:
        """Records one call."""
        self.calls.append((url, token, body))
        return self.result


@dataclass
class FakeSleep:
    """Records each wait, and stops the command on a set call."""

    interrupt_on: int = 0
    calls: list[float] = field(default_factory=list)

    def __call__(self, seconds: float) -> None:
        """Records one wait, raising KeyboardInterrupt on the set call."""
        self.calls.append(seconds)
        if len(self.calls) == self.interrupt_on:
            raise KeyboardInterrupt


def run(
    argv: list[str],
    environ: dict[str, str],
    send: FakeSend,
    sleep: FakeSleep | None = None,
) -> int:
    """Runs the command with a fixed clock."""
    return main(argv, environ, send, lambda: NOW, sleep or FakeSleep())


@pytest.mark.parametrize(
    ("environ", "argv"),
    [
        ({}, ["backfill"]),
        ({"CANARY_TOKEN": ""}, ["backfill"]),
        ({}, ["live"]),
    ],
)
def test_a_missing_token_stops_before_sending(
    environ: dict[str, str], argv: list[str], capsys: pytest.CaptureFixture[str]
) -> None:
    """Without a token the command ends with a message and sends nothing."""
    send = FakeSend()

    assert run(argv, environ, send) != 0

    assert send.calls == []
    assert "CANARY_TOKEN" in capsys.readouterr().err


def test_backfill_sends_each_device_at_each_time() -> None:
    """Backfill goes through the times oldest first, every device at each."""
    send = FakeSend()

    assert run(["backfill", "--interval", "3600"], TOKEN, send) == 0

    expected = [
        (
            "http://127.0.0.1:8000",
            "secret-token",
            {**compute_reading(0, device, at), "measured_at": at},
        )
        for at in backfill_times(NOW, 1, 3600)
        for device in ["living-room", "bedroom"]
    ]
    assert len(send.calls) == 50
    assert send.calls == expected


def test_backfill_follows_its_options() -> None:
    """Days, interval, devices, seed, and url change what backfill sends."""
    send = FakeSend()
    argv = [
        "backfill",
        "--days", "2",
        "--interval", "3600",
        "--device", "kitchen",
        "--device", "study",
        "--seed", "7",
        "--url", "http://pi.local:8000",
    ]  # fmt: skip

    assert run(argv, TOKEN, send) == 0

    expected = [
        (
            "http://pi.local:8000",
            "secret-token",
            {**compute_reading(7, device, at), "measured_at": at},
        )
        for at in backfill_times(NOW, 2, 3600)
        for device in ["kitchen", "study"]
    ]
    assert len(send.calls) == 98
    assert send.calls == expected


def test_backfill_stops_on_an_answer_other_than_201(
    capsys: pytest.CaptureFixture[str],
) -> None:
    """A refused reading ends backfill with the status and the body."""
    send = FakeSend(result=(422, '{"detail": "bad"}'))

    assert run(["backfill", "--interval", "3600"], TOKEN, send) != 0

    assert len(send.calls) == 1
    err = capsys.readouterr().err
    assert "422" in err
    assert '{"detail": "bad"}' in err


def test_live_sends_every_interval_until_stopped() -> None:
    """Live sends each device now, waits, and ends cleanly when interrupted."""
    send = FakeSend()
    sleep = FakeSleep(interrupt_on=2)

    assert run(["live"], TOKEN, send, sleep) == 0

    devices = ["living-room", "bedroom", "living-room", "bedroom"]
    assert [body["device"] for _, _, body in send.calls] == devices
    for _, _, body in send.calls:
        assert "measured_at" not in body
        assert body == compute_reading(0, str(body["device"]), NOW)
    assert sleep.calls == [60, 60]


def test_live_waits_for_the_interval_given() -> None:
    """Live waits the interval given between two rounds."""
    send = FakeSend()
    sleep = FakeSleep(interrupt_on=1)

    assert run(["live", "--interval", "10"], TOKEN, send, sleep) == 0

    assert sleep.calls == [10]
    assert len(send.calls) == 2


def test_live_stops_on_an_answer_other_than_201() -> None:
    """A refused reading ends live before it waits."""
    send = FakeSend(result=(401, ""))
    sleep = FakeSleep()

    assert run(["live"], TOKEN, send, sleep) != 0

    assert len(send.calls) == 1
    assert sleep.calls == []
