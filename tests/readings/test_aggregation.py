"""Tests of averaging a device's readings per bucket of time."""

import sqlite3
from collections.abc import Iterator

import pytest

from app.core.database import connect, create_schema
from app.features.readings.aggregation import average_per_bucket
from app.features.readings.schemas import AveragePoint

# A multiple of 300, so that it starts a bucket of 60 and of 300 seconds.
T = 1796274000

# co2_ppm, temperature_c, humidity_percent
type Values = tuple[int, float, float]


@pytest.fixture
def connection() -> Iterator[sqlite3.Connection]:
    """Give an empty in-memory database with the schema."""
    connection = connect(":memory:")
    create_schema(connection)
    yield connection
    connection.close()


def store(
    connection: sqlite3.Connection, device: str, measured_at: int, values: Values
) -> None:
    """Store one reading directly, without the repository."""
    co2_ppm, temperature_c, humidity_percent = values
    with connection:
        connection.execute(
            "INSERT INTO readings"
            " (measured_at, device, co2_ppm, temperature_c, humidity_percent)"
            " VALUES (?, ?, ?, ?, ?)",
            (measured_at, device, co2_ppm, temperature_c, humidity_percent),
        )


def averages(point: AveragePoint) -> tuple[float, float, float]:
    """Give a point's averages in the order of `Values`."""
    return (point.co2_ppm_avg, point.temperature_c_avg, point.humidity_percent_avg)


@pytest.fixture
def the_set(connection: sqlite3.Connection) -> sqlite3.Connection:
    """Store three readings of `living-room` and one of `bedroom`."""
    store(connection, "living-room", T, (800, 20.0, 40.0))
    store(connection, "living-room", T + 60, (900, 22.0, 42.0))
    store(connection, "living-room", T + 300, (1000, 24.0, 50.0))
    store(connection, "bedroom", T, (2000, 30.0, 60.0))
    return connection


def test_averages_one_device_per_bucket(the_set: sqlite3.Connection) -> None:
    """Each bucket averages the device's readings in it; other devices are left out."""
    points = average_per_bucket(the_set, "living-room", T, T + 600, 300)

    assert [(point.start, point.count) for point in points] == [(T, 2), (T + 300, 1)]
    assert averages(points[0]) == pytest.approx((850.0, 21.0, 41.0))
    assert averages(points[1]) == pytest.approx((1000.0, 24.0, 50.0))


def test_to_is_not_included(the_set: sqlite3.Connection) -> None:
    """A reading at `to` is outside the range."""
    points = average_per_bucket(the_set, "living-room", T, T + 300, 300)

    assert [point.start for point in points] == [T]


def test_readings_before_from_are_left_out(the_set: sqlite3.Connection) -> None:
    """A bucket that starts before `from_` averages only the readings from `from_`."""
    points = average_per_bucket(the_set, "living-room", T + 60, T + 600, 300)

    assert points[0].start == T
    assert points[0].count == 1
    assert points[0].co2_ppm_avg == pytest.approx(900.0)


def test_a_device_without_readings_gives_no_points(
    the_set: sqlite3.Connection,
) -> None:
    """A device name that was never stored gives an empty list."""
    assert average_per_bucket(the_set, "kitchen", T, T + 600, 300) == []


def test_a_range_without_readings_gives_no_points(
    the_set: sqlite3.Connection,
) -> None:
    """A range after every reading gives an empty list."""
    assert average_per_bucket(the_set, "living-room", T + 900, T + 1800, 300) == []
