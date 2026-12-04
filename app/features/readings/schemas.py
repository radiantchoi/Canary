"""Request and response models of readings, with the allowed values of the spec."""

from typing import Annotated

from pydantic import BaseModel, Field, StringConstraints

type DeviceName = Annotated[str, StringConstraints(pattern=r"^[a-z0-9-]{1,32}$")]


class ReadingRequest(BaseModel):
    """The body of `POST /api/readings`: one reading sent by a device."""

    device: DeviceName
    co2_ppm: int = Field(ge=0, le=40000)
    temperature_c: float = Field(ge=-45, le=130)
    humidity_percent: float = Field(ge=0, le=100)
    rssi_dbm: int | None = None
    uptime_s: int | None = None
    measured_at: int | None = None
