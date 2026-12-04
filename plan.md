# Readings Repository Implementation Plan

## 1. Goal & Context
- **Goal:** Store a reading, and read each device's latest reading and the CO2 its verdict follows from, in SQL.
- **Branch:** `feature/readings-repository`
- **Scope:** `app/features/readings/repository.py`, `tests/readings/test_repository.py`.
- **Out of Scope:** Averages (`aggregation.py`). Setting `measured_at` from the server's time, the verdict itself, `stale`, and the accuracy range (the service of a later round joins them). Opening connections per request. Endpoints.
- **References:**
  - Spec: `docs/features/Readings.md` (Storage, Ventilation Verdict, List the Devices, Service Flow)
  - `docs/decisions.md`: "Query API of Readings" (the verdict is computed when asked for), "The ventilation verdict is per device and starts at \"not needed\""
  - `docs/stack/stack.md`: General Rule 4
  - Code: `app/core/database.py` (`connect`, `create_schema`), `app/features/readings/schemas.py` (`Reading`)

## 2. Technical Decisions
- **Architecture:** Functions that take a `sqlite3.Connection` as their first argument. They take and return `Reading` from `schemas.py`, never a row. The module imports nothing from `verdict.py`: the thresholds come in as arguments, so the service passes `verdict.VENTILATION_NOT_NEEDED_UP_TO_PPM` and `verdict.VENTILATION_NEEDED_FROM_PPM`.
- **Libraries:** None.
- **Data Model:** No change. "Stored last" means the greatest `rowid`.
- **Interfaces** (the service of a later round uses these names):
  - `insert_reading(connection: sqlite3.Connection, reading: Reading) -> None`: inserts one row inside `with connection:`.
  - `latest_readings(connection: sqlite3.Connection) -> list[Reading]`: for each device, the reading with the greatest `measured_at`, and of several with that `measured_at` the one stored last. In order of `device`. Empty list when the table is empty.
  - `latest_co2_outside_band(connection: sqlite3.Connection, not_needed_up_to_ppm: int, needed_from_ppm: int) -> dict[str, int]`: for each device that has a reading with `co2_ppm <= not_needed_up_to_ppm` or `co2_ppm >= needed_from_ppm`, the `co2_ppm` of the latest such reading (greatest `measured_at`, then stored last). A device with no such reading has no key.
  - Each query is one SQL statement that lets SQLite pick the latest rows (for example with `ROW_NUMBER() OVER (PARTITION BY device ORDER BY measured_at DESC, rowid DESC)`); no function loads all rows to choose in Python.
- **In the tests:** a fixture gives `connect(":memory:")` after `create_schema`. `reading(device, co2_ppm, measured_at)` is a helper in the test file that builds `Reading(device=device, co2_ppm=co2_ppm, temperature_c=23.4, humidity_percent=41.2, measured_at=measured_at)`; readings are stored with `insert_reading` in the order listed. `T = 1796274000`. `band` means calling `latest_co2_outside_band(connection, 800, 1000)`.

## 3. Todo List

### T1: Store a reading
- [ ] **T1.1 TEST:** In `tests/readings/test_repository.py`:
  - `insert_reading` of `Reading(device="living-room", co2_ppm=812, temperature_c=23.4, humidity_percent=41.2, rssi_dbm=-58, uptime_s=86400, measured_at=1796274300)`: `SELECT measured_at, device, co2_ppm, temperature_c, humidity_percent, rssi_dbm, uptime_s FROM readings` gives exactly `[(1796274300, "living-room", 812, 23.4, 41.2, -58, 86400)]`.
  - `insert_reading` of `reading("bedroom", 700, T)` (no `rssi_dbm`, no `uptime_s`): the row has `NULL` in `rssi_dbm` and `uptime_s`.
  - On a file `tmp_path / "canary.sqlite3"` (with `create_schema`), after `insert_reading` of one reading, a second connection from `connect` on the same file counts 1 row: the insert is committed.
- [ ] **T1.2 IMPL:** `insert_reading`.

### T2: Latest reading of each device
- [ ] **T2.1 TEST:**
  - Empty table: `latest_readings` is `[]`.
  - Stored `reading("living-room", 700, T)`, `reading("living-room", 812, T + 300)`, `reading("bedroom", 900, T + 200)`: the result is `[reading("bedroom", 900, T + 200), reading("living-room", 812, T + 300)]`, equal as `Reading` objects.
  - Stored `reading("living-room", 812, T + 300)` then `reading("living-room", 700, T)` (an earlier one stored late): the result is `[reading("living-room", 812, T + 300)]`.
  - Stored `reading("living-room", 812, T)` then `reading("living-room", 900, T)` (same `measured_at`): the result is `[reading("living-room", 900, T)]`.
  - Stored the full reading of T1's first scenario: the result is `[that reading]`, with `rssi_dbm == -58` and `uptime_s == 86400`; stored `reading("bedroom", 700, T)` alone: its `rssi_dbm` and `uptime_s` are `None`.
- [ ] **T2.2 IMPL:** `latest_readings`.

### T3: The CO2 a verdict follows from
- [ ] **T3.1 TEST:** Readings of one device are stored at `T`, `T + 60`, `T + 120`, ... in the order of the list, unless the scenario says otherwise.
  - Empty table: `band` is `{}`.
  - `living-room` `[1200, 900, 850]`: `{"living-room": 1200}`.
  - `living-room` `[1000, 800]`: `{"living-room": 800}`.
  - `living-room` `[801, 999]`: `{}`.
  - `living-room` `[800]`: `{"living-room": 800}`; `[1000]`: `{"living-room": 1000}`.
  - Stored `reading("living-room", 700, T + 120)` then `reading("living-room", 1200, T)`: `{"living-room": 700}` (order of `measured_at`, not of storing).
  - Stored `reading("living-room", 1200, T)` then `reading("living-room", 700, T)`: `{"living-room": 700}` (stored last).
  - `living-room` `[1200]`, `bedroom` `[700, 900]`, `kitchen` `[850]`: `{"living-room": 1200, "bedroom": 700}`.
  - `latest_co2_outside_band(connection, 500, 2000)` on `living-room` `[2100, 1500, 450, 900]`: `{"living-room": 450}` (the thresholds come from the arguments).
- [ ] **T3.2 IMPL:** `latest_co2_outside_band`.
- [ ] **T3.3 REFACTOR:** If `latest_readings` and `latest_co2_outside_band` repeat the same SQL for picking the latest row, share it inside the module.

## 4. Definition of Done
- [ ] Readings can be stored, and each device's latest reading and the CO2 its verdict follows from can be read, each with one query.
- [ ] The verify command passes

## 5. Blocked
Leave this section empty when writing the plan. An implementer that stops instead of guessing adds an entry in the form below. Whoever resolves the entry deletes it.
```markdown
- **Stopped at:** [Task item, e.g. T1.2]
- **Reason:** [What is unclear, missing, or failing; for a failed command, the command and its output]
- **Needs:** [The answer or change that would let the work continue]
```
