"""Tests of the simulation script."""

from itertools import pairwise

from tools.simulate import backfill_times, compute_reading

WEEK_START = 1796188800
DAY = 86400
DEVICES = ["living-room", "bedroom"]
SEEDS = [0, 1]


def week() -> range:
    """Every 60 seconds over the week the tests look at."""
    return range(WEEK_START, WEEK_START + 7 * DAY, 60)


def test_same_inputs_give_the_same_reading() -> None:
    """A reading depends on the seed, the device, and the time alone."""
    first = compute_reading(0, "living-room", 1796274300)
    second = compute_reading(0, "living-room", 1796274300)
    assert first == second


def test_values_stay_in_their_ranges_and_types() -> None:
    """Every value stays within the range the spec gives, with its type."""
    for device in DEVICES:
        for seed in SEEDS:
            for at in week():
                reading = compute_reading(seed, device, at)
                assert reading["device"] == device
                assert type(reading["co2_ppm"]) is int
                assert type(reading["rssi_dbm"]) is int
                assert type(reading["uptime_s"]) is int
                assert type(reading["temperature_c"]) is float
                assert type(reading["humidity_percent"]) is float
                assert 400 <= reading["co2_ppm"] <= 2500
                assert 18 <= reading["temperature_c"] <= 28
                assert 30 <= reading["humidity_percent"] <= 60
                assert -80 <= reading["rssi_dbm"] <= -40
                assert reading["uptime_s"] >= 0


def test_co2_crosses_both_thresholds_within_any_day() -> None:
    """Within any 24 hours, CO2 goes above 1000 and below 800."""
    for device in DEVICES:
        for seed in SEEDS:
            for k in range(21):
                start = WEEK_START + k * 21600
                window = [
                    compute_reading(seed, device, at)["co2_ppm"]
                    for at in range(start, start + DAY, 60)
                ]
                assert max(window) > 1000
                assert min(window) < 800


def test_temperature_and_humidity_change_slowly() -> None:
    """Between two readings a minute apart, the two values move only a little."""
    for device in DEVICES:
        for at in week():
            before = compute_reading(0, device, at)
            after = compute_reading(0, device, at + 60)
            assert abs(after["temperature_c"] - before["temperature_c"]) <= 0.1
            assert abs(after["humidity_percent"] - before["humidity_percent"]) <= 0.5


def test_uptime_grows_with_time() -> None:
    """Uptime grows by the time that passed between two readings."""
    before = compute_reading(0, "living-room", 1796274300)
    after = compute_reading(0, "living-room", 1796274300 + 60)
    assert after["uptime_s"] - before["uptime_s"] == 60


def test_seed_and_device_change_the_readings() -> None:
    """Another seed or another device gives other CO2 values."""
    first_day = range(WEEK_START, WEEK_START + DAY, 60)
    assert any(
        compute_reading(0, "living-room", at)["co2_ppm"]
        != compute_reading(1, "living-room", at)["co2_ppm"]
        for at in first_day
    )
    assert any(
        compute_reading(0, "living-room", at)["co2_ppm"]
        != compute_reading(0, "bedroom", at)["co2_ppm"]
        for at in first_day
    )


def test_backfill_times_cover_the_days_up_to_now() -> None:
    """Backfill starts the given days ago and steps by the interval up to now."""
    times = backfill_times(1796275200, 1, 3600)
    assert len(times) == 25
    assert times[0] == 1796188800
    assert times[-1] == 1796275200
    assert all(later - earlier == 3600 for earlier, later in pairwise(times))


def test_backfill_times_stop_before_now_when_the_interval_does_not_divide() -> None:
    """The last time is the last one that is not after now."""
    times = backfill_times(1796275200, 1, 7000)
    assert len(times) == 13
    assert times[0] == 1796188800
    assert times[-1] == 1796272800


def test_backfill_times_of_a_week_every_minute() -> None:
    """A week every minute has one time per minute, plus now."""
    assert len(backfill_times(1796275200, 7, 60)) == 7 * 1440 + 1
