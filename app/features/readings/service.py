"""The flow that joins storage, aggregation, the verdict, and the schemas."""

import sqlite3
from typing import Literal, cast

from app.features.readings import verdict
from app.features.readings.aggregation import average_per_bucket
from app.features.readings.repository import (
    insert_reading,
    latest_co2_outside_band,
    latest_readings,
)
from app.features.readings.schemas import (
    Averages,
    AveragesQuery,
    DeviceState,
    Reading,
    ReadingRequest,
)

# `verdict.outside_accuracy_range` names only these two fields; the cast tells mypy.
type OutsideAccuracyRange = list[Literal["co2_ppm", "temperature_c"]]


def receive_reading(
    connection: sqlite3.Connection, request: ReadingRequest, now: int
) -> Reading:
    """Store one reading sent by a device.

    Args:
        connection: The connection to store it on.
        request: The reading as the device sent it.
        now: The server's time, in unix seconds, used when the request has no
            `measured_at`.

    Returns:
        The stored reading, with `measured_at` always filled in.
    """
    reading = Reading(
        device=request.device,
        co2_ppm=request.co2_ppm,
        temperature_c=request.temperature_c,
        humidity_percent=request.humidity_percent,
        rssi_dbm=request.rssi_dbm,
        uptime_s=request.uptime_s,
        measured_at=request.measured_at if request.measured_at is not None else now,
    )
    insert_reading(connection, reading)
    return reading


def list_devices(connection: sqlite3.Connection, now: int) -> list[DeviceState]:
    """Read the current state of every device that has a reading.

    Args:
        connection: The connection to read from.
        now: The server's time, in unix seconds.

    Returns:
        One item per device, in order of device.
    """
    latest = latest_readings(connection)
    co2_outside_band = latest_co2_outside_band(
        connection,
        verdict.VENTILATION_NOT_NEEDED_UP_TO_PPM,
        verdict.VENTILATION_NEEDED_FROM_PPM,
    )
    return [
        DeviceState(
            device=reading.device,
            ventilation_needed=verdict.ventilation_needed(
                co2_outside_band.get(reading.device)
            ),
            stale=verdict.is_stale(reading.measured_at, now),
            outside_accuracy_range=cast(
                "OutsideAccuracyRange",
                verdict.outside_accuracy_range(reading.co2_ppm, reading.temperature_c),
            ),
            latest=reading,
        )
        for reading in latest
    ]


def device_averages(
    connection: sqlite3.Connection, device: str, query: AveragesQuery
) -> Averages:
    """Average one device's readings in the query's range per bucket of time.

    Args:
        connection: The connection to read from.
        device: The device whose readings are averaged.
        query: The range and the bucket length.

    Returns:
        The averages of the device, with one point per bucket that holds a reading.
    """
    return Averages(
        device=device,
        bucket_s=query.bucket_s,
        points=average_per_bucket(
            connection, device, query.from_, query.to, query.bucket_s
        ),
    )
