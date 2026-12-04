"""Tests of the flow that joins storage, aggregation, and the verdict."""

import sqlite3
from collections.abc import Iterator
from typing import Any

import pytest

from app.core.database import connect, create_schema
from app.features.readings import service
from app.features.readings.repository import latest_readings
from app.features.readings.schemas import (
    AveragePoint,
    Averages,
    AveragesQuery,
    DeviceState,
    Reading,
    ReadingRequest,
)

# A multiple of 300, so that it starts a bucket of 300 seconds.
NOW = 1796275200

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
def connection() -> Iterator[sqlite3.Connection]:
    """An in-memory database with the schema created."""
    connection = connect(":memory:")
    create_schema(connection)
    yield connection
    connection.close()


def receive(
    connection: sqlite3.Connection, body: dict[str, Any], now: int = NOW
) -> Reading:
    """Store one reading through the service, as the endpoint does."""
    request = ReadingRequest.model_validate(body)
    return service.receive_reading(connection, request, now)


def store(
    connection: sqlite3.Connection,
    device: str,
    co2_ppm: int,
    measured_at: int,
    extra: dict[str, Any] | None = None,
) -> Reading:
    """Store one reading with fixed temperature and humidity, plus `extra` fields."""
    body: dict[str, Any] = {
        "device": device,
        "co2_ppm": co2_ppm,
        "temperature_c": 23.4,
        "humidity_percent": 41.2,
        "measured_at": measured_at,
    }
    if extra is not None:
        body.update(extra)
    return receive(connection, body)


def test_receive_without_measured_at_uses_now(connection: sqlite3.Connection) -> None:
    """A request without `measured_at` is stored with the server's time."""
    without_measured_at = {
        key: value for key, value in EXAMPLE.items() if key != "measured_at"
    }

    reading = receive(connection, without_measured_at)

    expected = Reading.model_validate({**EXAMPLE, "measured_at": NOW})
    assert reading == expected
    assert latest_readings(connection) == [expected]


def test_receive_keeps_the_devices_measured_at(connection: sqlite3.Connection) -> None:
    """A request with `measured_at` keeps it."""
    reading = receive(connection, EXAMPLE)

    assert reading.measured_at == 1796274300
    assert latest_readings(connection) == [reading]


def test_list_devices_of_an_empty_table(connection: sqlite3.Connection) -> None:
    """With no readings, there is no device."""
    assert service.list_devices(connection, NOW) == []


def test_list_devices_gives_each_device_its_state(
    connection: sqlite3.Connection,
) -> None:
    """Each device's item carries its verdict, staleness, accuracy, and latest reading."""
    bedroom = store(connection, "bedroom", 380, NOW - 120, {"temperature_c": 65.0})
    store(connection, "living-room", 1200, NOW - 300)
    living_room_latest = store(connection, "living-room", 900, NOW - 240)

    states = service.list_devices(connection, NOW)

    assert states == [
        DeviceState(
            device="bedroom",
            ventilation_needed=False,
            stale=False,
            outside_accuracy_range=["co2_ppm", "temperature_c"],
            latest=bedroom,
        ),
        DeviceState(
            device="living-room",
            ventilation_needed=True,
            stale=False,
            outside_accuracy_range=[],
            latest=living_room_latest,
        ),
    ]


def test_a_reading_601_seconds_old_is_stale(connection: sqlite3.Connection) -> None:
    """A latest reading more than 600 seconds before now makes the device stale."""
    store(connection, "living-room", 812, NOW - 601)

    [state] = service.list_devices(connection, NOW)

    assert state.stale is True


def test_a_reading_600_seconds_old_is_not_stale(connection: sqlite3.Connection) -> None:
    """A latest reading exactly 600 seconds before now is not stale."""
    store(connection, "living-room", 812, NOW - 600)

    [state] = service.list_devices(connection, NOW)

    assert state.stale is False


def test_the_verdict_follows_measured_at_not_storing_order(
    connection: sqlite3.Connection,
) -> None:
    """A reading stored late with an earlier `measured_at` is not the latest."""
    latest = store(connection, "living-room", 700, NOW - 60)
    store(connection, "living-room", 1200, NOW - 300)

    [state] = service.list_devices(connection, NOW)

    assert state.ventilation_needed is False
    assert state.latest == latest


def test_a_device_whose_readings_are_all_inside_the_band_needs_no_ventilation(
    connection: sqlite3.Connection,
) -> None:
    """A device with no verdict yet starts at not needed."""
    store(connection, "living-room", 900, NOW - 60)

    [state] = service.list_devices(connection, NOW)

    assert state.ventilation_needed is False


@pytest.fixture
def the_set(connection: sqlite3.Connection) -> sqlite3.Connection:
    """Store three readings of `living-room` and one of `bedroom`."""
    store(
        connection,
        "living-room",
        800,
        NOW - 600,
        {"temperature_c": 20.0, "humidity_percent": 40.0},
    )
    store(
        connection,
        "living-room",
        900,
        NOW - 540,
        {"temperature_c": 22.0, "humidity_percent": 42.0},
    )
    store(
        connection,
        "living-room",
        1000,
        NOW - 300,
        {"temperature_c": 24.0, "humidity_percent": 50.0},
    )
    store(connection, "bedroom", 2000, NOW - 600)
    return connection


def query() -> AveragesQuery:
    """The query of the averages scenario: 600 seconds in buckets of 300."""
    return AveragesQuery.model_validate({"from": NOW - 600, "to": NOW, "bucket_s": 300})


def test_device_averages(the_set: sqlite3.Connection) -> None:
    """The readings of one device are averaged per bucket of time."""
    averages = service.device_averages(the_set, "living-room", query())

    assert averages == Averages(
        device="living-room",
        bucket_s=300,
        points=[
            AveragePoint(
                start=NOW - 600,
                co2_ppm_avg=850.0,
                temperature_c_avg=21.0,
                humidity_percent_avg=41.0,
                count=2,
            ),
            AveragePoint(
                start=NOW - 300,
                co2_ppm_avg=1000.0,
                temperature_c_avg=24.0,
                humidity_percent_avg=50.0,
                count=1,
            ),
        ],
    )


def test_device_averages_of_a_device_without_readings(
    the_set: sqlite3.Connection,
) -> None:
    """A device name that was never stored gives no points."""
    averages = service.device_averages(the_set, "kitchen", query())

    assert averages.points == []
