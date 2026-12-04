"""Sends readings to a running Canary server in place of the devices."""

import json
import math
import urllib.error
import urllib.request
import zlib
from typing import TypedDict

DAY_S = 86400
# Eight hours: people come and go, and a window is opened, about three times a day.
CO2_CYCLE_S = 8 * 3600
# The simulated devices are taken to have booted on 2026-01-01 and never rebooted.
BOOT_TIME = 1767225600


class SimulatedReading(TypedDict):
    """A reading as a device would send it, without its time."""

    device: str
    co2_ppm: int
    temperature_c: float
    humidity_percent: float
    rssi_dbm: int
    uptime_s: int


def wave(at: int, period: int, offset: int) -> float:
    """A sine between -1 and 1 that repeats every `period` seconds.

    Args:
        at: The time, in unix seconds.
        period: Seconds of one full cycle.
        offset: Seconds the cycle is shifted by.

    Returns:
        The value of the sine at `at`.
    """
    return math.sin(2 * math.pi * ((at + offset) % period) / period)


def compute_reading(seed: int, device: str, at: int) -> SimulatedReading:
    """Computes the reading of a device at a time.

    The same seed, device, and time always give the same reading. The seed and the
    device shift the cycles, so devices and seeds do not move in step.

    Args:
        seed: Chooses one of many possible sets of readings.
        device: The name of the device.
        at: The time of the reading, in unix seconds.

    Returns:
        The reading.
    """
    # crc32 rather than hash(): hash() of a string changes from one run to the next.
    offset = zlib.crc32(f"{seed}:{device}".encode())
    co2 = 1000 + 450 * wave(at, CO2_CYCLE_S, offset) + 50 * wave(at, 2700, offset)
    return {
        "device": device,
        "co2_ppm": round(co2),
        "temperature_c": round(23 + 3 * wave(at, DAY_S, offset), 2),
        "humidity_percent": round(45 + 10 * wave(at, DAY_S, offset // 7), 1),
        "rssi_dbm": round(-60 + 8 * wave(at, 3 * 3600, offset // 13)),
        "uptime_s": max(0, at - BOOT_TIME),
    }


def backfill_times(now: int, days: int, interval: int) -> list[int]:
    """Lists the times to fill, oldest first.

    Args:
        now: The current time, in unix seconds.
        days: How many days back to start.
        interval: Seconds between two times.

    Returns:
        Every `interval` seconds from `days` days before `now`, up to `now`.
    """
    return list(range(now - days * DAY_S, now + 1, interval))


def send_reading(url: str, token: str, body: dict[str, object]) -> tuple[int, str]:
    """Sends one reading to the server.

    Args:
        url: Where the server is, without a trailing slash.
        token: The token the server expects.
        body: The reading, sent as JSON.

    Returns:
        The status of the answer and its body as text, for an error status too.
    """
    request = urllib.request.Request(
        url + "/api/readings",
        data=json.dumps(body).encode(),
        headers={
            "Authorization": f"Bearer {token}",
            "Content-Type": "application/json",
        },
        method="POST",
    )
    try:
        with urllib.request.urlopen(request) as response:
            return response.status, response.read().decode()
    except urllib.error.HTTPError as error:
        # The caller decides what an error status means, so it comes back as a result.
        return error.code, error.read().decode()
