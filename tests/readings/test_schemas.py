"""Tests of the request and response models of readings."""

import time
from typing import Any

import pytest
from pydantic import ValidationError

from app.features.readings.schemas import (
    Averages,
    AveragesQuery,
    DeviceState,
    Reading,
    ReadingRequest,
)

EXAMPLE: dict[str, Any] = {
    "device": "living-room",
    "co2_ppm": 812,
    "temperature_c": 23.4,
    "humidity_percent": 41.2,
    "rssi_dbm": -58,
    "uptime_s": 86400,
    "measured_at": 1796274300,
}

REQUIRED_FIELDS = ["device", "co2_ppm", "temperature_c", "humidity_percent"]


@pytest.fixture(autouse=True)
def fixed_clock(monkeypatch: pytest.MonkeyPatch) -> None:
    """Fix the server's clock 300 seconds before `measured_at` of the example."""
    monkeypatch.setattr(time, "time", lambda: 1796274000.0)


def example_with(name: str, value: object) -> dict[str, object]:
    """Return the example with one field set to a value."""
    return EXAMPLE | {name: value}


def test_example_is_accepted_with_every_value() -> None:
    """The spec's example is accepted, and every field keeps its value."""
    reading = ReadingRequest.model_validate(EXAMPLE)

    assert reading.model_dump() == EXAMPLE


def test_only_required_fields_leave_optional_ones_none() -> None:
    """A request with only the required fields has no optional values."""
    body = {name: EXAMPLE[name] for name in REQUIRED_FIELDS}

    reading = ReadingRequest.model_validate(body)

    assert reading.rssi_dbm is None
    assert reading.uptime_s is None
    assert reading.measured_at is None


@pytest.mark.parametrize("name", REQUIRED_FIELDS)
def test_missing_required_field_is_rejected(name: str) -> None:
    """Each required field must be present."""
    body = {key: value for key, value in EXAMPLE.items() if key != name}

    with pytest.raises(ValidationError):
        ReadingRequest.model_validate(body)


@pytest.mark.parametrize("name", REQUIRED_FIELDS)
def test_null_required_field_is_rejected(name: str) -> None:
    """Each required field must not be null."""
    with pytest.raises(ValidationError):
        ReadingRequest.model_validate(example_with(name, None))


@pytest.mark.parametrize(
    ("name", "value"),
    [
        ("device", "a"),
        ("device", "a" * 32),
        ("device", "room-2"),
        ("co2_ppm", 0),
        ("co2_ppm", 40000),
        ("temperature_c", -45),
        ("temperature_c", 130),
        ("humidity_percent", 0),
        ("humidity_percent", 100),
        ("rssi_dbm", -127),
        ("rssi_dbm", 0),
        ("uptime_s", 0),
        ("measured_at", 1),
        ("measured_at", 1796274300),
    ],
)
def test_allowed_value_is_accepted(name: str, value: object) -> None:
    """A value at the edge of its allowed values is accepted."""
    ReadingRequest.model_validate(example_with(name, value))


@pytest.mark.parametrize(
    ("name", "value"),
    [
        ("device", ""),
        ("device", "a" * 33),
        ("device", "Living-Room"),
        ("device", "living_room"),
        ("device", "living room"),
        ("device", "거실"),
        ("co2_ppm", -1),
        ("co2_ppm", 40001),
        ("temperature_c", -45.1),
        ("temperature_c", 130.1),
        ("humidity_percent", -0.1),
        ("humidity_percent", 100.1),
        ("rssi_dbm", -128),
        ("rssi_dbm", 1),
        ("uptime_s", -1),
        ("measured_at", 0),
        ("measured_at", -1),
        ("measured_at", 1796274301),
    ],
)
def test_value_outside_allowed_values_is_rejected(name: str, value: object) -> None:
    """A value just outside its allowed values is rejected."""
    with pytest.raises(ValidationError):
        ReadingRequest.model_validate(example_with(name, value))


@pytest.mark.parametrize(
    ("name", "value"),
    [
        ("co2_ppm", "812"),
        ("co2_ppm", 812.0),
        ("co2_ppm", True),
        ("rssi_dbm", "-58"),
        ("rssi_dbm", -58.0),
        ("rssi_dbm", True),
        ("uptime_s", "86400"),
        ("uptime_s", 86400.0),
        ("uptime_s", True),
        ("measured_at", "1796274300"),
        ("measured_at", 1796274300.0),
        ("measured_at", True),
        ("temperature_c", "23.4"),
        ("temperature_c", True),
        ("humidity_percent", "41.2"),
        ("humidity_percent", True),
        ("device", 123),
    ],
)
def test_value_of_another_type_is_rejected(name: str, value: object) -> None:
    """A request field accepts only its own JSON type, without conversion."""
    with pytest.raises(ValidationError):
        ReadingRequest.model_validate(example_with(name, value))


@pytest.mark.parametrize(
    ("name", "value"), [("temperature_c", 23), ("humidity_percent", 41)]
)
def test_integer_number_is_accepted_as_float(name: str, value: int) -> None:
    """A number field accepts an integer and keeps it as a float."""
    reading = ReadingRequest.model_validate(example_with(name, value))

    kept = getattr(reading, name)
    assert kept == float(value)
    assert isinstance(kept, float)


DEVICE_STATE_EXAMPLE: dict[str, Any] = {
    "device": "living-room",
    "ventilation_needed": True,
    "stale": False,
    "outside_accuracy_range": [],
    "latest": EXAMPLE | {"co2_ppm": 1042},
}

AVERAGES_EXAMPLE: dict[str, Any] = {
    "device": "living-room",
    "bucket_s": 300,
    "points": [
        {
            "start": 1796274300,
            "co2_ppm_avg": 812.4,
            "temperature_c_avg": 23.4,
            "humidity_percent_avg": 41.2,
            "count": 5,
        }
    ],
}


def test_stored_reading_requires_measured_at() -> None:
    """A stored Reading always has `measured_at`."""
    body = {key: value for key, value in EXAMPLE.items() if key != "measured_at"}

    with pytest.raises(ValidationError):
        Reading.model_validate(body)


def test_device_state_dumps_as_the_spec_example() -> None:
    """A device state gives the JSON of the spec, keys in the spec's order."""
    dumped = DeviceState.model_validate(DEVICE_STATE_EXAMPLE).model_dump(mode="json")

    assert dumped == DEVICE_STATE_EXAMPLE
    assert list(dumped) == list(DEVICE_STATE_EXAMPLE)
    assert list(dumped["latest"]) == list(DEVICE_STATE_EXAMPLE["latest"])


def test_outside_accuracy_range_accepts_co2_and_temperature() -> None:
    """`outside_accuracy_range` may name `co2_ppm` and `temperature_c`."""
    state = DEVICE_STATE_EXAMPLE | {
        "outside_accuracy_range": ["co2_ppm", "temperature_c"]
    }

    DeviceState.model_validate(state)


def test_outside_accuracy_range_rejects_humidity() -> None:
    """`humidity_percent` has no accuracy range, so it is never named."""
    state = DEVICE_STATE_EXAMPLE | {"outside_accuracy_range": ["humidity_percent"]}

    with pytest.raises(ValidationError):
        DeviceState.model_validate(state)


def test_averages_dump_as_the_spec_example() -> None:
    """Averages give the JSON of the spec, keys in the spec's order."""
    dumped = Averages.model_validate(AVERAGES_EXAMPLE).model_dump(mode="json")

    assert dumped == AVERAGES_EXAMPLE
    assert list(dumped) == list(AVERAGES_EXAMPLE)
    assert list(dumped["points"][0]) == list(AVERAGES_EXAMPLE["points"][0])


def test_averages_without_points_dump_an_empty_list() -> None:
    """Averages with no bucket give an empty `points`."""
    averages = Averages.model_validate(AVERAGES_EXAMPLE | {"points": []})

    assert averages.model_dump(mode="json")["points"] == []


QUERY_EXAMPLE: dict[str, Any] = {"from": 1796188800, "to": 1796275200, "bucket_s": 300}


def test_query_example_is_accepted() -> None:
    """The spec's example query is accepted, with `from` as `from_`."""
    query = AveragesQuery.model_validate(QUERY_EXAMPLE)

    assert query.from_ == 1796188800
    assert query.to == 1796275200
    assert query.bucket_s == 300


def test_query_values_as_strings_are_accepted() -> None:
    """Values arrive as strings in a query string, and are accepted."""
    strings = {name: str(value) for name, value in QUERY_EXAMPLE.items()}

    query = AveragesQuery.model_validate(strings)

    assert (query.from_, query.to, query.bucket_s) == (1796188800, 1796275200, 300)


@pytest.mark.parametrize(
    "query",
    [
        {"from": 0, "to": 150000, "bucket_s": 300},
        {"from": 0, "to": 3600, "bucket_s": 60},
    ],
)
def test_allowed_query_is_accepted(query: dict[str, int]) -> None:
    """Exactly 500 buckets, and a bucket of 60 seconds, are allowed."""
    AveragesQuery.model_validate(query)


@pytest.mark.parametrize(
    "query",
    [
        {"from": 0, "to": 150001, "bucket_s": 300},
        {"from": 0, "to": 3600, "bucket_s": 59},
        {"from": -1, "to": 3600, "bucket_s": 300},
        {"from": 3600, "to": 3600, "bucket_s": 300},
        {"from": 3600, "to": 3000, "bucket_s": 300},
    ],
)
def test_query_outside_allowed_values_is_rejected(query: dict[str, int]) -> None:
    """More than 500 buckets, a short bucket, or a bad range is rejected."""
    with pytest.raises(ValidationError):
        AveragesQuery.model_validate(query)


@pytest.mark.parametrize("name", ["from", "to", "bucket_s"])
def test_query_missing_parameter_is_rejected(name: str) -> None:
    """Each query parameter is required."""
    query = {key: value for key, value in QUERY_EXAMPLE.items() if key != name}

    with pytest.raises(ValidationError):
        AveragesQuery.model_validate(query)
