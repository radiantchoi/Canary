"""Tests of the database connection and table."""

import sqlite3
import threading
from pathlib import Path

from app.core.database import connect, create_schema


def test_schema_creates_the_table_and_index() -> None:
    """The schema holds the `readings` table and its index."""
    connection = connect(":memory:")
    create_schema(connection)

    names = {
        (row[0], row[1])
        for row in connection.execute("SELECT type, name FROM sqlite_master")
    }

    assert ("table", "readings") in names
    assert ("index", "idx_readings_device_measured_at") in names


def test_table_has_the_columns_of_the_spec() -> None:
    """The columns, their types, and which ones are required match the spec."""
    connection = connect(":memory:")
    create_schema(connection)

    columns = [
        (row[1], row[2], row[3])
        for row in connection.execute("PRAGMA table_info(readings)")
    ]

    assert columns == [
        ("measured_at", "INTEGER", 1),
        ("device", "TEXT", 1),
        ("co2_ppm", "INTEGER", 1),
        ("temperature_c", "REAL", 1),
        ("humidity_percent", "REAL", 1),
        ("rssi_dbm", "INTEGER", 0),
        ("uptime_s", "INTEGER", 0),
    ]


def test_index_covers_device_then_measured_at() -> None:
    """The index orders readings by device, then by time."""
    connection = connect(":memory:")
    create_schema(connection)

    columns = [
        row[2]
        for row in connection.execute(
            "PRAGMA index_info(idx_readings_device_measured_at)"
        )
    ]

    assert columns == ["device", "measured_at"]


def test_schema_can_be_created_twice() -> None:
    """Creating the schema again on the same database raises nothing."""
    connection = connect(":memory:")

    create_schema(connection)
    create_schema(connection)


def test_schema_keeps_existing_readings(tmp_path: Path) -> None:
    """Creating the schema on an existing file keeps its rows."""
    path = str(tmp_path / "canary.sqlite3")
    connection = connect(path)
    create_schema(connection)
    with connection:
        connection.execute(
            "INSERT INTO readings VALUES (?, ?, ?, ?, ?, ?, ?)",
            (1796274300, "living-room", 812, 23.4, 41.2, None, None),
        )
    connection.close()

    reopened = connect(path)
    create_schema(reopened)

    assert reopened.execute("SELECT COUNT(*) FROM readings").fetchone()[0] == 1


def test_connection_works_from_another_thread(tmp_path: Path) -> None:
    """A connection can be used on a thread other than the one that opened it."""
    connection = connect(str(tmp_path / "canary.sqlite3"))
    results: list[int] = []
    errors: list[sqlite3.ProgrammingError] = []

    def select_one() -> None:
        try:
            results.append(connection.execute("SELECT 1").fetchone()[0])
        except sqlite3.ProgrammingError as error:
            errors.append(error)

    thread = threading.Thread(target=select_one)
    thread.start()
    thread.join()

    assert errors == []
    assert results == [1]
