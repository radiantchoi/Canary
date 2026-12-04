"""Request and response models of readings, with the allowed values of the spec."""

import time
from typing import Annotated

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
