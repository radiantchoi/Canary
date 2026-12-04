# Readings Simulation Implementation Plan

## 1. Goal & Context
- **Goal:** `tools/simulate.py` sends readings to a running server in place of the devices, with `backfill` and `live`.
- **Branch:** `feature/readings-simulation`
- **Scope:** `tools/__init__.py`, `tools/simulate.py`, `tests/tools/__init__.py`, `tests/tools/test_simulate.py`.
- **Out of Scope:** Any file under `app/`. The script imports nothing from the server.
- **References:**
  - Spec: `docs/features/Readings.md` (Simulation Script, Entities, Receive a Reading)
  - `docs/decisions.md`: "The simulation script: backfill and live"

## 2. Technical Decisions
- **Architecture:** Computing a reading is a pure function. Sending, the clock, and waiting are passed into `main`, so tests run without a network or real time.
- **Libraries:** None. Sending uses `urllib.request`; arguments use `argparse`.
- **Data Model:** None.
- **Interfaces:**
  - `class SimulatedReading(TypedDict)` with `device: str`, `co2_ppm: int`, `temperature_c: float`, `humidity_percent: float`, `rssi_dbm: int`, `uptime_s: int`.
  - `compute_reading(seed: int, device: str, at: int) -> SimulatedReading`: depends on its arguments alone. `at` is unix seconds. How the values move is the implementer's choice, within T1.
  - `backfill_times(now: int, days: int, interval: int) -> list[int]`: `now - days * 86400`, then every `interval` seconds, up to and including the last time not after `now`.
  - `send_reading(url: str, token: str, body: dict[str, object]) -> tuple[int, str]`: `POST` of `body` as JSON to `url + "/api/readings"`, with `Authorization: Bearer <token>` and `Content-Type: application/json`. Returns the status and the response body as text, also for an error status (it does not raise for one).
  - `main(argv: list[str], environ: Mapping[str, str], send: Callable[[str, str, dict[str, object]], tuple[int, str]], now: Callable[[], int], sleep: Callable[[float], None]) -> int`: parses `argv`, runs the mode, returns the exit code.
  - When the file is run, it calls `main(sys.argv[1:], os.environ, send_reading, lambda: int(time.time()), time.sleep)` and exits with its result.
  - Order of sending: for each time, each device in the order given (default `living-room`, then `bedroom`).
  - Messages go to standard error.
- **Package files:** `tools/__init__.py` holds `"""Tools that run beside the Canary server."""`; `tests/tools/__init__.py` holds `"""Tests of the tools."""`.

## 3. Todo List

### T1: Computing a reading
- [x] **T1.1 TEST:** In `tests/tools/test_simulate.py`. "The week" means every 60 seconds from `1796188800` up to but not including `1796188800 + 7 * 86400`.
  - `compute_reading(0, "living-room", 1796274300)` called twice gives equal results.
  - Over the week, for `living-room` and `bedroom`, seeds `0` and `1`: `400 <= co2_ppm <= 2500`, `18 <= temperature_c <= 28`, `30 <= humidity_percent <= 60`, `-80 <= rssi_dbm <= -40`, `uptime_s >= 0`; `co2_ppm`, `rssi_dbm`, `uptime_s` are `int` and `temperature_c`, `humidity_percent` are `float`; `device` equals the device given.
  - For `living-room` and `bedroom`, seeds `0` and `1`, and each 24-hour window starting at `1796188800 + k * 21600` for `k` from 0 to 20, sampled every 60 seconds: the largest `co2_ppm` is above 1000 and the smallest is below 800.
  - Over the week, for each device and seed `0`, between two readings 60 seconds apart: `temperature_c` changes by at most 0.1 and `humidity_percent` by at most 0.5.
  - `compute_reading(0, d, t + 60).uptime_s - compute_reading(0, d, t).uptime_s == 60` for `d = "living-room"` and `t = 1796274300`.
  - Over the first 24 hours of the week, the `co2_ppm` of seed `0` and seed `1` for `living-room` differ at least once, and the `co2_ppm` of `living-room` and `bedroom` for seed `0` differ at least once.
- [x] **T1.2 IMPL:** `SimulatedReading` and `compute_reading`.

### T2: Backfill times
- [x] **T2.1 TEST:**
  - `backfill_times(1796275200, 1, 3600)` has 25 items, first `1796188800`, last `1796275200`, each 3600 after the one before.
  - `backfill_times(1796275200, 1, 7000)` has 13 items, first `1796188800`, last `1796272800`.
  - `backfill_times(1796275200, 7, 60)` has `7 * 1440 + 1` items.
- [x] **T2.2 IMPL:** `backfill_times`.

### T3: Sending one reading
- [x] **T3.1 TEST:** A `http.server.HTTPServer` on `127.0.0.1` port `0`, in a thread, records each request and answers with a status and body the test sets.
  - Answering `201` with `{"ok": true}`: `send_reading("http://127.0.0.1:<port>", "secret-token", {"device": "living-room", "co2_ppm": 812})` returns `(201, '{"ok": true}')`; the server saw method `POST`, path `/api/readings`, `Authorization: Bearer secret-token`, `Content-Type: application/json`, and a body that parses to the dict sent.
  - Answering `422` with `{"detail": "bad"}`: it returns `(422, '{"detail": "bad"}')` and raises nothing.
- [x] **T3.2 IMPL:** `send_reading`.

### T4: The command
- [x] **T4.1 TEST:** `main` with a fake `send` that records its calls and returns `(201, "{}")`, `now` returning `1796275200`, and a fake `sleep`. "Token" means `environ = {"CANARY_TOKEN": "secret-token"}`.
  - `environ = {}` and `["backfill"]`: returns a non-zero code, `send` is never called, and standard error contains `CANARY_TOKEN`. The same with `{"CANARY_TOKEN": ""}`, and with `["live"]`.
  - Token, `["backfill", "--interval", "3600"]`: returns `0`; `send` is called 50 times; the calls go through the times of `backfill_times(1796275200, 1, 3600)` in order, `living-room` then `bedroom` at each; every call has url `http://127.0.0.1:8000` and token `secret-token`; each body is `compute_reading(0, device, time)` plus `measured_at` equal to that time.
  - Token, `["backfill", "--days", "2", "--interval", "3600", "--device", "kitchen", "--device", "study", "--seed", "7", "--url", "http://pi.local:8000"]`: 98 calls (49 times × 2), devices `kitchen` then `study`, url `http://pi.local:8000`, bodies from seed `7`.
  - Token, `["backfill", "--interval", "3600"]`, with `send` returning `(422, '{"detail": "bad"}')`: returns a non-zero code after exactly 1 call, and standard error contains `422` and `{"detail": "bad"}`.
  - Token, `["live"]`, with `sleep` raising `KeyboardInterrupt` on its 2nd call: returns `0`; `send` is called 4 times (`living-room`, `bedroom`, `living-room`, `bedroom`); no body has `measured_at`; each body equals `compute_reading(0, device, 1796275200)`; `sleep` was called with `60`.
  - Token, `["live", "--interval", "10"]`, `sleep` raising `KeyboardInterrupt` on its 1st call: `sleep` was called with `10`, and `send` 2 times.
  - Token, `["live"]` with `send` returning `(401, "")`: returns a non-zero code after 1 call, and `sleep` is never called.
- [x] **T4.2 IMPL:** `main`, its arguments, and the two modes.
- [x] **T4.3 REFACTOR:** If `main` is long, split it into one function per mode.

## 4. Definition of Done
- [x] `uv run python tools/simulate.py backfill --days 7` and `uv run python tools/simulate.py live` send readings as the spec describes, and stop with a message on a missing token or an answer other than `201`.
- [x] The verify command passes

## 5. Blocked
Leave this section empty when writing the plan. An implementer that stops instead of guessing adds an entry in the form below. Whoever resolves the entry deletes it.
```markdown
- **Stopped at:** [Task item, e.g. T1.2]
- **Reason:** [What is unclear, missing, or failing; for a failed command, the command and its output]
- **Needs:** [The answer or change that would let the work continue]
```
