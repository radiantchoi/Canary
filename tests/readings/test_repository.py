"""Tests of the SQL that stores and reads readings."""

import sqlite3
from collections.abc import Iterator
from pathlib import Path

import pytest

from app.core.database import connect, create_schema
from app.features.readings.repository import (
    insert_reading,
    latest_co2_outside_band,
    latest_readings,
)
from app.features.readings.schemas import Reading

T = 1796274000

FULL_READING = Reading(
    device="living-room",
    co2_ppm=812,
    temperature_c=23.4,
    humidity_percent=41.2,
    rssi_dbm=-58,
    uptime_s=86400,
    measured_at=1796274300,
)


@pytest.fixture
def connection() -> Iterator[sqlite3.Connection]:
    """An in-memory database with the schema created."""
    connection = connect(":memory:")
    create_schema(connection)
    yield connection
    connection.close()


def reading(device: str, co2_ppm: int, measured_at: int) -> Reading:
    """Build a reading with fixed temperature and humidity and no extras."""
    return Reading(
        device=device,
        co2_ppm=co2_ppm,
        temperature_c=23.4,
        humidity_percent=41.2,
        measured_at=measured_at,
    )


def store(connection: sqlite3.Connection, *readings: Reading) -> None:
    """Store the readings in the order given."""
    for each in readings:
        insert_reading(connection, each)


def test_insert_stores_every_field(connection: sqlite3.Connection) -> None:
    """A stored reading keeps every field in its column."""
    insert_reading(connection, FULL_READING)

    rows = connection.execute(
        "SELECT measured_at, device, co2_ppm, temperature_c, humidity_percent,"
        " rssi_dbm, uptime_s FROM readings"
    ).fetchall()

    assert rows == [(1796274300, "living-room", 812, 23.4, 41.2, -58, 86400)]


def test_insert_stores_null_for_missing_extras(
    connection: sqlite3.Connection,
) -> None:
    """A reading without `rssi_dbm` and `uptime_s` stores NULL in them."""
    insert_reading(connection, reading("bedroom", 700, T))

    row = connection.execute("SELECT rssi_dbm, uptime_s FROM readings").fetchone()

    assert row == (None, None)


def test_insert_is_committed(tmp_path: Path) -> None:
    """Another connection on the same file sees the inserted reading."""
    path = str(tmp_path / "canary.sqlite3")
    writer = connect(path)
    create_schema(writer)

    insert_reading(writer, reading("bedroom", 700, T))

    reader = connect(path)
    assert reader.execute("SELECT COUNT(*) FROM readings").fetchone()[0] == 1
    reader.close()
    writer.close()


def test_latest_readings_of_empty_table(connection: sqlite3.Connection) -> None:
    """With no readings, there is no latest reading."""
    assert latest_readings(connection) == []


def test_latest_readings_gives_each_device_in_order(
    connection: sqlite3.Connection,
) -> None:
    """Each device gives its latest reading, in order of device."""
    store(
        connection,
        reading("living-room", 700, T),
        reading("living-room", 812, T + 300),
        reading("bedroom", 900, T + 200),
    )

    assert latest_readings(connection) == [
        reading("bedroom", 900, T + 200),
        reading("living-room", 812, T + 300),
    ]


def test_latest_readings_follows_measured_at(connection: sqlite3.Connection) -> None:
    """An earlier reading stored late is not the latest."""
    store(
        connection,
        reading("living-room", 812, T + 300),
        reading("living-room", 700, T),
    )

    assert latest_readings(connection) == [reading("living-room", 812, T + 300)]


def test_latest_readings_breaks_ties_by_storing_order(
    connection: sqlite3.Connection,
) -> None:
    """Of readings with the same `measured_at`, the one stored last is the latest."""
    store(
        connection,
        reading("living-room", 812, T),
        reading("living-room", 900, T),
    )

    assert latest_readings(connection) == [reading("living-room", 900, T)]


def test_latest_readings_keeps_the_extras(connection: sqlite3.Connection) -> None:
    """The latest reading carries `rssi_dbm` and `uptime_s`."""
    store(connection, FULL_READING)

    [latest] = latest_readings(connection)

    assert latest == FULL_READING
    assert latest.rssi_dbm == -58
    assert latest.uptime_s == 86400


def test_latest_readings_without_extras(connection: sqlite3.Connection) -> None:
    """A reading stored without extras gives `None` for them."""
    store(connection, reading("bedroom", 700, T))

    [latest] = latest_readings(connection)

    assert latest.rssi_dbm is None
    assert latest.uptime_s is None


def store_series(
    connection: sqlite3.Connection, device: str, co2_values: list[int]
) -> None:
    """Store a device's CO2 values at `T`, `T + 60`, `T + 120`, ... in order."""
    for index, co2_ppm in enumerate(co2_values):
        insert_reading(connection, reading(device, co2_ppm, T + 60 * index))


def band(connection: sqlite3.Connection) -> dict[str, int]:
    """The CO2 a verdict follows from, with the thresholds 800 and 1000."""
    return latest_co2_outside_band(connection, 800, 1000)


def test_band_of_empty_table(connection: sqlite3.Connection) -> None:
    """With no readings, no device has a CO2 to follow."""
    assert band(connection) == {}


def test_band_skips_readings_inside_the_band(connection: sqlite3.Connection) -> None:
    """Readings inside the band leave the last one outside it in force."""
    store_series(connection, "living-room", [1200, 900, 850])

    assert band(connection) == {"living-room": 1200}


def test_band_takes_the_latest_outside(connection: sqlite3.Connection) -> None:
    """Of readings outside the band, the latest one counts."""
    store_series(connection, "living-room", [1000, 800])

    assert band(connection) == {"living-room": 800}


def test_band_without_readings_outside(connection: sqlite3.Connection) -> None:
    """A device whose readings are all inside the band has no key."""
    store_series(connection, "living-room", [801, 999])

    assert band(connection) == {}


@pytest.mark.parametrize("co2_ppm", [800, 1000])
def test_band_thresholds_are_outside(
    connection: sqlite3.Connection, co2_ppm: int
) -> None:
    """A reading equal to a threshold is outside the band."""
    store_series(connection, "living-room", [co2_ppm])

    assert band(connection) == {"living-room": co2_ppm}


def test_band_follows_measured_at(connection: sqlite3.Connection) -> None:
    """The order of `measured_at` counts, not the order of storing."""
    store(
        connection,
        reading("living-room", 700, T + 120),
        reading("living-room", 1200, T),
    )

    assert band(connection) == {"living-room": 700}


def test_band_breaks_ties_by_storing_order(connection: sqlite3.Connection) -> None:
    """Of readings with the same `measured_at`, the one stored last counts."""
    store(
        connection,
        reading("living-room", 1200, T),
        reading("living-room", 700, T),
    )

    assert band(connection) == {"living-room": 700}


def test_band_is_per_device(connection: sqlite3.Connection) -> None:
    """Each device has its own CO2; a device with none outside has no key."""
    store_series(connection, "living-room", [1200])
    store_series(connection, "bedroom", [700, 900])
    store_series(connection, "kitchen", [850])

    assert band(connection) == {"living-room": 1200, "bedroom": 700}


def test_band_uses_the_given_thresholds(connection: sqlite3.Connection) -> None:
    """The thresholds come from the arguments."""
    store_series(connection, "living-room", [2100, 1500, 450, 900])

    assert latest_co2_outside_band(connection, 500, 2000) == {"living-room": 450}
