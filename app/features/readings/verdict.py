"""Judging a device's state from plain values.

The module imports nothing from the project, so the query and the service can use it
without depending on schemas.
"""

VENTILATION_NEEDED_FROM_PPM = 1000
VENTILATION_NOT_NEEDED_UP_TO_PPM = 800
STALE_AFTER_S = 600

# The SCD41 specifies its accuracy only inside these ranges (datasheet 1.5).
CO2_ACCURACY_RANGE_PPM = (400, 5000)
TEMPERATURE_ACCURACY_RANGE_C = (-10.0, 60.0)


def ventilation_needed(latest_co2_outside_band_ppm: int | None) -> bool:
    """Return the ventilation verdict after all of a device's readings.

    Between the two thresholds the previous verdict stays, so the verdict follows from
    the latest reading outside that band alone.

    Args:
        latest_co2_outside_band_ppm: The ``co2_ppm`` of the device's latest reading
            that is not between 801 and 999, or None when there is no such reading.

    Returns:
        True when ventilation is needed.

    Raises:
        ValueError: If the value is inside the band, between 801 and 999.
    """
    if latest_co2_outside_band_ppm is None:
        return False
    if latest_co2_outside_band_ppm >= VENTILATION_NEEDED_FROM_PPM:
        return True
    if latest_co2_outside_band_ppm <= VENTILATION_NOT_NEEDED_UP_TO_PPM:
        return False
    raise ValueError(
        f"{latest_co2_outside_band_ppm} ppm is inside the band where the verdict stays"
    )


def is_stale(measured_at: int, now: int) -> bool:
    """Return whether a device has stopped sending.

    Args:
        measured_at: Unix seconds of the device's latest reading.
        now: The server's time, in unix seconds.

    Returns:
        True when the reading is more than ``STALE_AFTER_S`` seconds before now.
    """
    return now - measured_at > STALE_AFTER_S


def outside_accuracy_range(co2_ppm: int, temperature_c: float) -> list[str]:
    """Name the values of a reading that are outside their accuracy range.

    Args:
        co2_ppm: The reading's CO2 concentration.
        temperature_c: The reading's temperature.

    Returns:
        The names of the values outside their range, in the order ``co2_ppm``,
        ``temperature_c``. Both ends of each range are inside.
    """
    names = []
    co2_lowest, co2_highest = CO2_ACCURACY_RANGE_PPM
    if not co2_lowest <= co2_ppm <= co2_highest:
        names.append("co2_ppm")
    temperature_lowest, temperature_highest = TEMPERATURE_ACCURACY_RANGE_C
    if not temperature_lowest <= temperature_c <= temperature_highest:
        names.append("temperature_c")
    return names
