"""Request and response models of readings, with the allowed values of the spec."""

import time
from typing import Annotated, Literal

from pydantic import BaseModel, ConfigDict, Field, StringConstraints, field_validator

type DeviceName = Annotated[str, StringConstraints(pattern=r"^[a-z0-9-]{1,32}$")]

# How far ahead of the server's clock a device's `measured_at` may be.
MAX_SECONDS_AHEAD = 300


class ReadingRequest(BaseModel):
    """The body of `POST /api/readings`: one reading sent by a device."""

    # A device sends JSON: a value of the wrong type is an error, not to be converted.
    model_config = ConfigDict(strict=True)

    device: DeviceName
    co2_ppm: int = Field(ge=0, le=40000)
    temperature_c: float = Field(ge=-45, le=130)
    humidity_percent: float = Field(ge=0, le=100)
    rssi_dbm: int | None = Field(default=None, ge=-127, le=0)
    uptime_s: int | None = Field(default=None, ge=0)
    measured_at: int | None = Field(default=None, gt=0)

    @field_validator("measured_at")
    @classmethod
    def reject_future_time(cls, measured_at: int | None) -> int | None:
        """Reject a `measured_at` more than 300 seconds ahead of the server's time."""
        latest_allowed = int(time.time()) + MAX_SECONDS_AHEAD
        if measured_at is not None and measured_at > latest_allowed:
            raise ValueError(f"must be at most {latest_allowed}")
        return measured_at


class Reading(BaseModel):
    """A stored reading, as the responses give it."""

    device: DeviceName
    co2_ppm: int = Field(ge=0, le=40000)
    temperature_c: float = Field(ge=-45, le=130)
    humidity_percent: float = Field(ge=0, le=100)
    rssi_dbm: int | None = Field(default=None, ge=-127, le=0)
    uptime_s: int | None = Field(default=None, ge=0)
    measured_at: int = Field(gt=0)


class DeviceState(BaseModel):
    """One item of `GET /api/devices`: a device's latest reading and its verdict."""

    device: DeviceName
    ventilation_needed: bool
    stale: bool
    outside_accuracy_range: list[Literal["co2_ppm", "temperature_c"]]
    latest: Reading


class AveragePoint(BaseModel):
    """The averages of one bucket of time."""

    start: int
    co2_ppm_avg: float
    temperature_c_avg: float
    humidity_percent_avg: float
    count: int


class Averages(BaseModel):
    """The response of `GET /api/devices/{device}/averages`."""

    device: DeviceName
    bucket_s: int
    points: list[AveragePoint]
