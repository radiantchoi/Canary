"""The SQLite connection and the schema of the database."""

import sqlite3

_SCHEMA = """
CREATE TABLE IF NOT EXISTS readings (
  measured_at       INTEGER NOT NULL,  -- unix seconds; server time unless the device sent one
  device            TEXT    NOT NULL,
  co2_ppm           INTEGER NOT NULL,
  temperature_c     REAL    NOT NULL,
  humidity_percent  REAL    NOT NULL,
  rssi_dbm          INTEGER,
  uptime_s          INTEGER
);
CREATE INDEX IF NOT EXISTS idx_readings_device_measured_at
  ON readings(device, measured_at);
"""


def connect(path: str) -> sqlite3.Connection:
    """Open the SQLite database at `path`.

    FastAPI may run a dependency and its endpoint on different threads, so the
    connection is not tied to the thread that opened it.

    Args:
        path: Path of the SQLite file, or `":memory:"`.

    Returns:
        An open connection.
    """
    return sqlite3.connect(path, check_same_thread=False)


def create_schema(connection: sqlite3.Connection) -> None:
    """Create the `readings` table and its index if they do not exist yet.

    Args:
        connection: The connection to create them on.
    """
    with connection:
        connection.executescript(_SCHEMA)
