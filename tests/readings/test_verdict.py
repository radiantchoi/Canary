"""Tests of the ventilation verdict, staleness, and the accuracy range."""

import pytest

from app.features.readings.verdict import (
    is_stale,
    outside_accuracy_range,
    ventilation_needed,
)


def test_no_reading_outside_the_band_is_not_needed() -> None:
    """A device with no reading outside 801 to 999 starts at "not needed"."""
    assert ventilation_needed(None) is False


@pytest.mark.parametrize("co2_ppm", [1000, 40000])
def test_from_1000_is_needed(co2_ppm: int) -> None:
    """A latest reading of 1000 or more means ventilation is needed."""
    assert ventilation_needed(co2_ppm) is True


@pytest.mark.parametrize("co2_ppm", [800, 0])
def test_up_to_800_is_not_needed(co2_ppm: int) -> None:
    """A latest reading of 800 or less means ventilation is not needed."""
    assert ventilation_needed(co2_ppm) is False


@pytest.mark.parametrize("co2_ppm", [801, 900, 999])
def test_a_value_inside_the_band_is_rejected(co2_ppm: int) -> None:
    """A value from 801 to 999 is a caller's mistake."""
    with pytest.raises(ValueError):
        ventilation_needed(co2_ppm)


def _latest_outside_band(readings: list[int]) -> int | None:
    """Return the last value not between 801 and 999, or None."""
    outside = [co2_ppm for co2_ppm in readings if not 801 <= co2_ppm <= 999]
    return outside[-1] if outside else None


@pytest.mark.parametrize(
    ("readings", "expected"),
    [
        ([], False),
        ([900], False),
        ([1000], True),
        ([1000, 900], True),
        ([1000, 900, 801], True),
        ([1000, 900, 800], False),
        ([1200, 750, 999], False),
        ([600, 1000, 850, 999, 801], True),
    ],
)
def test_agrees_with_the_rule_followed_reading_by_reading(
    readings: list[int], expected: bool
) -> None:
    """The verdict from the latest value outside the band matches the hysteresis."""
    assert ventilation_needed(_latest_outside_band(readings)) is expected


NOW = 1796275200


@pytest.mark.parametrize(
    ("measured_at", "expected"),
    [
        (NOW, False),
        (NOW - 600, False),
        (NOW - 601, True),
        (NOW + 300, False),
    ],
)
def test_stale_after_600_seconds(measured_at: int, expected: bool) -> None:
    """A reading is stale only when it is more than 600 seconds before now."""
    assert is_stale(measured_at, NOW) is expected


@pytest.mark.parametrize(
    ("co2_ppm", "temperature_c", "expected"),
    [
        (400, -10, []),
        (5000, 60, []),
        (812, 23.4, []),
        (399, 20.0, ["co2_ppm"]),
        (5001, 20.0, ["co2_ppm"]),
        (800, -10.1, ["temperature_c"]),
        (800, 60.1, ["temperature_c"]),
        (380, 65.0, ["co2_ppm", "temperature_c"]),
    ],
)
def test_names_the_values_outside_the_accuracy_range(
    co2_ppm: int, temperature_c: float, expected: list[str]
) -> None:
    """Both ends of each range are inside; the names keep the order of the fields."""
    assert outside_accuracy_range(co2_ppm, temperature_c) == expected
