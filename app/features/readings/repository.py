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


def latest_co2_outside_band(
    connection: sqlite3.Connection, not_needed_up_to_ppm: int, needed_from_ppm: int
) -> dict[str, int]:
    """Read, for each device, the CO2 of its latest reading outside the band.

    The band lies strictly between the two thresholds; a reading at or beyond
    either one is outside it. The latest is the one with the greatest
    `measured_at`; of several with that `measured_at`, the one stored last.

    Args:
        connection: The connection to read from.
        not_needed_up_to_ppm: CO2 at or below which ventilation is not needed.
        needed_from_ppm: CO2 at or above which ventilation is needed.

    Returns:
        The CO2 of each device that has a reading outside the band.
    """
    rows = connection.execute(
        """
        SELECT device, co2_ppm
        FROM (
          SELECT device, co2_ppm, ROW_NUMBER() OVER (
            PARTITION BY device ORDER BY measured_at DESC, rowid DESC
          ) AS position
          FROM readings
          WHERE co2_ppm <= ? OR co2_ppm >= ?
        )
        WHERE position = 1
        """,
        (not_needed_up_to_ppm, needed_from_ppm),
    ).fetchall()
    return {device: co2_ppm for device, co2_ppm in rows}
