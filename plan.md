# Readings Aggregation Implementation Plan

## 1. Goal & Context
- **Goal:** Average one device's readings in a time range per bucket of time, in SQL.
- **Branch:** `feature/readings-aggregation`
- **Scope:** `app/features/readings/aggregation.py`, `tests/readings/test_aggregation.py`.
- **Out of Scope:** Validating `from`, `to`, and `bucket_s` (`AveragesQuery` in `schemas.py` already does it). Storing readings (`repository.py`). Endpoints.
- **References:**
  - Spec: `docs/features/Readings.md` (Averages of a Device)
  - `docs/stack/stack.md`: General Rules 4 and 5 (aggregate in SQL; read only the rows a response needs)
  - Code: `app/core/database.py` (`connect`, `create_schema`), `app/features/readings/schemas.py` (`AveragePoint`)

## 2. Technical Decisions
- **Architecture:** One function that takes a `sqlite3.Connection` as its first argument and returns `AveragePoint` objects from `schemas.py`, never rows.
- **Libraries:** None.
- **Data Model:** No change.
- **Interface** (the service of a later round uses this name):
  - `average_per_bucket(connection: sqlite3.Connection, device: str, from_: int, to: int, bucket_s: int) -> list[AveragePoint]`: one SQL statement that groups the device's readings with `from_ <= measured_at < to` by `measured_at / bucket_s * bucket_s` (integer division), and gives for each bucket its `start`, the averages of `co2_ppm`, `temperature_c`, `humidity_percent`, and the count. In order of `start`. Buckets without a reading are left out. Averages are not rounded.
- **In the tests:** a fixture gives `connect(":memory:")` after `create_schema`. Rows are stored by a helper in the test file, `store(connection, device, measured_at, co2_ppm, temperature_c, humidity_percent)`, which runs `INSERT INTO readings (measured_at, device, co2_ppm, temperature_c, humidity_percent) VALUES (?, ?, ?, ?, ?)` inside `with connection:` (the test does not use `repository.py`, which another branch builds). `T = 1796274000`, a multiple of 300. Compare floats with `pytest.approx`.

## 3. Todo List

### T1: Averages per bucket
- [ ] **T1.1 TEST:** In `tests/readings/test_aggregation.py`, with "the set" stored: `living-room` at `T` (800, 20.0, 40.0), at `T + 60` (900, 22.0, 42.0), at `T + 300` (1000, 24.0, 50.0); `bedroom` at `T` (2000, 30.0, 60.0).
  - `average_per_bucket(connection, "living-room", T, T + 600, 300)` gives `[AveragePoint(start=T, co2_ppm_avg=850.0, temperature_c_avg=21.0, humidity_percent_avg=41.0, count=2), AveragePoint(start=T + 300, co2_ppm_avg=1000.0, temperature_c_avg=24.0, humidity_percent_avg=50.0, count=1)]`. The `bedroom` reading is in neither.
  - With `to = T + 300`: only the first point (`to` is not included).
  - With `from_ = T + 60` and `to = T + 600`: the first point has `start == T` (before `from_`), `count == 1`, and `co2_ppm_avg == 900.0`.
  - `average_per_bucket(connection, "kitchen", T, T + 600, 300)` gives `[]`; for `living-room` with `from_ = T + 900` and `to = T + 1800` it gives `[]`.
- [ ] **T1.2 IMPL:** `average_per_bucket`.

### T2: Order, gaps, and precision
- [ ] **T2.1 TEST:**
  - `living-room` stored at `T + 900` (1000, 24.0, 50.0), then at `T` (800, 20.0, 40.0): with `from_ = T`, `to = T + 1200`, `bucket_s = 300`, the starts are `[T, T + 900]` in this order (no points for `T + 300` and `T + 600`).
  - `living-room` stored at `T`, `T + 10`, `T + 20` with `co2_ppm` 801, 802, 802 (temperature 20.0, humidity 40.0): one point with `co2_ppm_avg == pytest.approx(2405 / 3)` and `count == 3`.
  - `bucket_s = 60`, `living-room` stored at `T`, `T + 59`, `T + 60`: the starts are `[T, T + 60]` with counts `[2, 1]`.
  - `from_` not a multiple of `bucket_s`: `living-room` at `T + 100` and `T + 200`, `from_ = T + 150`, `to = T + 600`, `bucket_s = 300`: one point, `start == T`, `count == 1`.
- [ ] **T2.2 IMPL:** Whatever T2.1 still needs; if it passes at once, check this item off with T2.1 and say so in the commit message.

## 4. Definition of Done
- [ ] One device's readings in a range can be averaged per bucket with one query.
- [ ] The verify command passes

## 5. Blocked
Leave this section empty when writing the plan. An implementer that stops instead of guessing adds an entry in the form below. Whoever resolves the entry deletes it.
```markdown
- **Stopped at:** [Task item, e.g. T1.2]
- **Reason:** [What is unclear, missing, or failing; for a failed command, the command and its output]
- **Needs:** [The answer or change that would let the work continue]
```
