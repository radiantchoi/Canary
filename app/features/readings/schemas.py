"""Request and response models of readings, with the allowed values of the spec."""

import time
from typing import Annotated, Literal, Self

from pydantic import (
    BaseModel,
    ConfigDict,
    Field,
    StringConstraints,
    field_validator,
    model_validator,
)

type DeviceName = Annotated[str, StringConstraints(pattern=r"^[a-z0-9-]{1,32}$")]

# What the SCD41 and the device can report, shared by requests and stored readings.
type Co2Ppm = Annotated[int, Field(ge=0, le=40000)]
type TemperatureC = Annotated[float, Field(ge=-45, le=130)]
type HumidityPercent = Annotated[float, Field(ge=0, le=100)]
type RssiDbm = Annotated[int, Field(ge=-127, le=0)]
type UptimeS = Annotated[int, Field(ge=0)]
type MeasuredAt = Annotated[int, Field(gt=0)]

# How far ahead of the server's clock a device's `measured_at` may be.
MAX_SECONDS_AHEAD = 300

# The most buckets one response of the averages holds, to protect the Pi's memory.
MAX_BUCKETS = 500


class ReadingRequest(BaseModel):
    """The body of `POST /api/readings`: one reading sent by a device."""

    # A device sends JSON: a value of the wrong type is an error, not to be converted.
    model_config = ConfigDict(strict=True)

    device: DeviceName
    co2_ppm: Co2Ppm
    temperature_c: TemperatureC
    humidity_percent: HumidityPercent
    rssi_dbm: RssiDbm | None = None
    uptime_s: UptimeS | None = None
    measured_at: MeasuredAt | None = None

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
    co2_ppm: Co2Ppm
    temperature_c: TemperatureC
    humidity_percent: HumidityPercent
    rssi_dbm: RssiDbm | None = None
    uptime_s: UptimeS | None = None
    measured_at: MeasuredAt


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


class AveragesQuery(BaseModel):
    """The query of `GET /api/devices/{device}/averages`."""

    from_: int = Field(alias="from", ge=0)
    to: int
    bucket_s: int = Field(ge=60)

    @model_validator(mode="after")
    def check_range(self) -> Self:
        """Reject an empty range, and a range of more than 500 buckets."""
        if self.to <= self.from_:
            raise ValueError("to must be more than from")
        if self.to - self.from_ > MAX_BUCKETS * self.bucket_s:
            raise ValueError(f"the range must hold at most {MAX_BUCKETS} buckets")
        return self
