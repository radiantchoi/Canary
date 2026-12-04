"""SQL that stores and reads readings."""

import sqlite3

from app.features.readings.schemas import Reading


def insert_reading(connection: sqlite3.Connection, reading: Reading) -> None:
    """Store one reading.

    Args:
        connection: The connection to store it on.
        reading: The reading to store.
    """
    with connection:
        connection.execute(
            "INSERT INTO readings (measured_at, device, co2_ppm, temperature_c,"
            " humidity_percent, rssi_dbm, uptime_s) VALUES (?, ?, ?, ?, ?, ?, ?)",
            (
                reading.measured_at,
                reading.device,
                reading.co2_ppm,
                reading.temperature_c,
                reading.humidity_percent,
                reading.rssi_dbm,
                reading.uptime_s,
            ),
        )
