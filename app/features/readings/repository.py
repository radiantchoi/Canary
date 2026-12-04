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


def latest_readings(connection: sqlite3.Connection) -> list[Reading]:
    """Read the latest reading of each device.

    The latest is the one with the greatest `measured_at`; of several with that
    `measured_at`, the one stored last.

    Args:
        connection: The connection to read from.

    Returns:
        One reading per device, in order of device; empty when nothing is stored.
    """
    rows = connection.execute(
        """
        SELECT measured_at, device, co2_ppm, temperature_c, humidity_percent,
               rssi_dbm, uptime_s
        FROM (
          SELECT *, ROW_NUMBER() OVER (
            PARTITION BY device ORDER BY measured_at DESC, rowid DESC
          ) AS position
          FROM readings
        )
        WHERE position = 1
        ORDER BY device
        """
    ).fetchall()
    return [
        Reading(
            measured_at=measured_at,
            device=device,
            co2_ppm=co2_ppm,
            temperature_c=temperature_c,
            humidity_percent=humidity_percent,
            rssi_dbm=rssi_dbm,
            uptime_s=uptime_s,
        )
        for (
            measured_at,
            device,
            co2_ppm,
            temperature_c,
            humidity_percent,
            rssi_dbm,
            uptime_s,
        ) in rows
    ]
