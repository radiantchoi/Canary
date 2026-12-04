"""API endpoints of readings."""

import sqlite3
from typing import Annotated

from fastapi import APIRouter, Depends, Query

from app.features.readings import service
from app.features.readings.dependencies import get_connection, get_now, require_token
from app.features.readings.schemas import (
    Averages,
    AveragesQuery,
    DeviceName,
    DeviceState,
    Reading,
    ReadingRequest,
)

router = APIRouter(prefix="/api")


@router.post(
    "/readings",
    status_code=201,
    response_model=Reading,
    dependencies=[Depends(require_token)],
)
def post_reading(
    connection: Annotated[sqlite3.Connection, Depends(get_connection)],
    request: ReadingRequest,
    now: Annotated[int, Depends(get_now)],
) -> Reading:
    """Store one reading sent by a device.

    The token is a dependency of the route, so it is checked before the body.
    """
    return service.receive_reading(connection, request, now)


@router.get("/devices", response_model=list[DeviceState])
def get_devices(
    connection: Annotated[sqlite3.Connection, Depends(get_connection)],
    now: Annotated[int, Depends(get_now)],
) -> list[DeviceState]:
    """Give the current state of every device that has a reading."""
    return service.list_devices(connection, now)


@router.get("/devices/{device}/averages", response_model=Averages)
def get_averages(
    device: DeviceName,
    query: Annotated[AveragesQuery, Query()],
    connection: Annotated[sqlite3.Connection, Depends(get_connection)],
) -> Averages:
    """Average one device's readings in the query's range per bucket of time."""
    return service.device_averages(connection, device, query)
