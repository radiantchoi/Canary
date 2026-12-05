"""Sends readings to a running Canary server in place of the devices."""

import argparse
import json
import math
import os
import sys
import time
import urllib.error
import urllib.request
import zlib
from collections.abc import Callable, Mapping
from typing import TypedDict

DAY_S = 86400
# Eight hours: people come and go, and a window is opened, about three times a day.
CO2_CYCLE_S = 8 * 3600
# The simulated devices are taken to have booted on 2026-01-01 and never rebooted.
BOOT_TIME = 1767225600
DEFAULT_DEVICES = ["living-room", "bedroom"]

type Send = Callable[[str, str, dict[str, object]], tuple[int, str]]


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


def parse_arguments(argv: list[str]) -> argparse.Namespace:
    """Reads the mode and the options from the command line.

    Args:
        argv: The arguments, without the program name.

    Returns:
        The mode as `mode`, and the options.
    """
    parser = argparse.ArgumentParser(
        description="Sends readings to a Canary server in place of the devices."
    )
    modes = parser.add_subparsers(dest="mode", required=True)
    backfill = modes.add_parser("backfill", help="fill the past days")
    backfill.add_argument("--days", type=int, default=1)
    live = modes.add_parser("live", help="send readings until stopped")
    for mode in (backfill, live):
        mode.add_argument("--url", default="http://127.0.0.1:8000")
        mode.add_argument("--device", action="append", dest="devices")
        mode.add_argument("--interval", type=int, default=60)
        mode.add_argument("--seed", type=int, default=0)
    arguments = parser.parse_args(argv)
    # With action="append", a default list would be appended to instead of replaced.
    arguments.devices = arguments.devices or DEFAULT_DEVICES
    return arguments


def main(
    argv: list[str],
    environ: Mapping[str, str],
    send: Send,
    now: Callable[[], int],
    sleep: Callable[[float], None],
) -> int:
    """Runs the script.

    Args:
        argv: The arguments, without the program name.
        environ: The environment, where the token is read from.
        send: Sends one reading and returns the status and body of the answer.
        now: The current time, in unix seconds.
        sleep: Waits the given seconds.

    Returns:
        The exit code: 0 when every reading was stored, 1 otherwise.
    """
    arguments = parse_arguments(argv)
    token = environ.get("CANARY_TOKEN", "")
    if not token:
        print("CANARY_TOKEN is not set; nothing was sent.", file=sys.stderr)
        return 1

    if arguments.mode == "backfill":
        return run_backfill(arguments, token, send, now())
    return run_live(arguments, token, send, now, sleep)


def send_round(
    arguments: argparse.Namespace, token: str, send: Send, at: int, backfill: bool
) -> bool:
    """Sends the reading of every device at one time.

    Args:
        arguments: The options of the command.
        token: The token the server expects.
        send: Sends one reading.
        at: The time of the readings, in unix seconds.
        backfill: Whether the readings carry `measured_at`.

    Returns:
        True when the server stored every reading. Otherwise it prints the answer
        and returns False at the first reading it refused.
    """
    for device in arguments.devices:
        body: dict[str, object] = dict(compute_reading(arguments.seed, device, at))
        if backfill:
            body["measured_at"] = at
        status, answer = send(arguments.url, token, body)
        if status != 201:
            print(f"The server answered {status}: {answer}", file=sys.stderr)
            return False
    return True


def run_backfill(
    arguments: argparse.Namespace, token: str, send: Send, now: int
) -> int:
    """Fills the past days with readings, oldest first.

    Args:
        arguments: The options of the command.
        token: The token the server expects.
        send: Sends one reading.
        now: The current time, in unix seconds.

    Returns:
        The exit code.
    """
    for at in backfill_times(now, arguments.days, arguments.interval):
        if not send_round(arguments, token, send, at, backfill=True):
            return 1
    return 0


def run_live(
    arguments: argparse.Namespace,
    token: str,
    send: Send,
    now: Callable[[], int],
    sleep: Callable[[float], None],
) -> int:
    """Sends readings every interval until stopped with Ctrl-C.

    Args:
        arguments: The options of the command.
        token: The token the server expects.
        send: Sends one reading.
        now: The current time, in unix seconds.
        sleep: Waits the given seconds.

    Returns:
        The exit code: 0 when stopped, 1 when the server refused a reading.
    """
    try:
        while True:
            if not send_round(arguments, token, send, now(), backfill=False):
                return 1
            sleep(arguments.interval)
    except KeyboardInterrupt:
        return 0


if __name__ == "__main__":
    sys.exit(
        main(
            sys.argv[1:], os.environ, send_reading, lambda: int(time.time()), time.sleep
        )
    )
