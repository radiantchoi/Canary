# Readings Schemas Implementation Plan

## 1. Goal & Context
- **Goal:** Define the request and response models of Readings, with the allowed values of the spec.
- **Branch:** `feature/readings-schemas`
- **Scope:** `app/features/__init__.py`, `app/features/readings/__init__.py`, `app/features/readings/schemas.py`, `tests/readings/__init__.py`, `tests/readings/test_schemas.py`.
- **Out of Scope:** Endpoints, storage, and the verdict. Setting `measured_at` to the server's time when it is missing (a later round, in `service.py`).
- **References:**
  - Spec: `docs/features/Readings.md` (Entities, API Interface)
  - `docs/decisions.md`: "Validation follows what the sensor can report", "Format of a reading", "Query API of Readings"

## 2. Technical Decisions
- **Architecture:** Pydantic models only. The module imports nothing from the project.
- **Libraries:** None.
- **Data Model:** None in the database.
- **Strict types in a request:** `ReadingRequest` validates in Pydantic's strict mode. An integer field accepts only an integer: `"812"`, `812.0`, and `true` are rejected. A number field accepts an integer or a float, but not a string or `true`. `AveragesQuery` is not strict, because query parameters arrive as strings. Fields the spec does not name are ignored (Pydantic's default).
- **Interfaces** (later rounds use these names). Field order in each model is the order of the spec's JSON examples.
  - `type DeviceName = Annotated[str, StringConstraints(pattern=r"^[a-z0-9-]{1,32}$")]`
  - `ReadingRequest`: the body of `POST /api/readings`. `device: DeviceName`; `co2_ppm: int` 0 to 40000; `temperature_c: float` -45 to 130; `humidity_percent: float` 0 to 100; `rssi_dbm: int | None` -127 to 0, default `None`; `uptime_s: int | None` 0 or more, default `None`; `measured_at: int | None` more than 0 and at most `int(time.time()) + 300`, default `None`. The module reads the clock with `time.time()`.
  - `Reading`: a stored Reading, used in responses. The same fields and bounds as `ReadingRequest`, except that `measured_at: int` is required and has no upper bound, and the model is not strict.
  - `DeviceState`: `device: DeviceName`, `ventilation_needed: bool`, `stale: bool`, `outside_accuracy_range: list[Literal["co2_ppm", "temperature_c"]]`, `latest: Reading`.
  - `AveragePoint`: `start: int`, `co2_ppm_avg: float`, `temperature_c_avg: float`, `humidity_percent_avg: float`, `count: int`.
  - `Averages`: `device: DeviceName`, `bucket_s: int`, `points: list[AveragePoint]`.
  - `AveragesQuery`: the query of `GET /api/devices/{device}/averages`. `from_: int` with alias `from`, 0 or more; `to: int`; `bucket_s: int`, 60 or more. A model validator rejects `to <= from_`, and `to - from_ > 500 * bucket_s`.
- **Package files** (`feature/readings-verdict` creates the same files with the same content, so they merge cleanly; copy each line exactly):
  - `app/features/__init__.py`: `"""Features of the Canary server."""`
  - `app/features/readings/__init__.py`: `"""Readings: receiving, storing, and judging readings."""`
  - `tests/readings/__init__.py`: `"""Tests of the readings feature."""`
- **In the tests:** "the example" is the request body of the spec: `{"device": "living-room", "co2_ppm": 812, "temperature_c": 23.4, "humidity_percent": 41.2, "rssi_dbm": -58, "uptime_s": 86400, "measured_at": 1796274300}`. "Rejected" means `model_validate` raises `pydantic.ValidationError`. Each change below is made to the example and validated with `ReadingRequest.model_validate`. Fix the clock with `monkeypatch.setattr(time, "time", lambda: 1796274000.0)` in every `ReadingRequest` test.

## 3. Todo List

### T1: Required fields and their bounds
- [x] **T1.1 TEST:** In `tests/readings/test_schemas.py`:
  - The example is accepted, and every field keeps its value.
  - Only `device`, `co2_ppm`, `temperature_c`, `humidity_percent` given: accepted, with `rssi_dbm`, `uptime_s`, `measured_at` all `None`.
  - Each of the four required fields missing: rejected. Each set to `null`: rejected.
  - `device`: `"a"` and `"a" * 32` and `"room-2"` accepted; `""`, `"a" * 33`, `"Living-Room"`, `"living_room"`, `"living room"`, `"거실"` rejected.
  - `co2_ppm`: `0` and `40000` accepted; `-1` and `40001` rejected.
  - `temperature_c`: `-45` and `130` accepted; `-45.1` and `130.1` rejected.
  - `humidity_percent`: `0` and `100` accepted; `-0.1` and `100.1` rejected.
- [x] **T1.2 IMPL:** `DeviceName` and `ReadingRequest` with the four required fields.

### T2: Optional fields
- [x] **T2.1 TEST:**
  - `rssi_dbm`: `-127` and `0` accepted; `-128` and `1` rejected.
  - `uptime_s`: `0` accepted; `-1` rejected.
  - `measured_at`: `1` accepted; `0` and `-1` rejected; `1796274300` (exactly 300 seconds ahead of the clock) accepted; `1796274301` rejected.
- [x] **T2.2 IMPL:** The three optional fields.

### T3: Strict types
- [x] **T3.1 TEST:**
  - `co2_ppm` as `"812"`, `812.0`, or `true`: rejected. The same for `rssi_dbm` (`"-58"`, `-58.0`, `true`), `uptime_s` (`"86400"`, `86400.0`, `true`), and `measured_at` (`"1796274300"`, `1796274300.0`, `true`).
  - `temperature_c` as `23` is accepted and gives `23.0`; as `"23.4"` or `true` it is rejected. The same for `humidity_percent` (`41` accepted, `"41.2"` and `true` rejected).
  - `device` as `123`: rejected.
- [x] **T3.2 IMPL:** Strict mode on `ReadingRequest`.

### T4: Response models
- [ ] **T4.1 TEST:**
  - `Reading.model_validate` of the example without `measured_at`: rejected.
  - `DeviceState` built from the spec's example of `GET /api/devices` (one item: `living-room`, `ventilation_needed` `true`, `stale` `false`, `outside_accuracy_range` `[]`, `latest` with `co2_ppm` 1042 and the other values of the example): `model_dump(mode="json")` equals that item, and its keys, and those of `latest`, are in the order of the spec's example.
  - `DeviceState` with `outside_accuracy_range` `["co2_ppm", "temperature_c"]` is accepted; with `["humidity_percent"]` it is rejected.
  - `Averages` built from the spec's example of the averages response (`device` `living-room`, `bucket_s` 300, one point: `start` 1796274300, `co2_ppm_avg` 812.4, `temperature_c_avg` 23.4, `humidity_percent_avg` 41.2, `count` 5): `model_dump(mode="json")` equals it, keys in the spec's order. With `points` `[]` it dumps `"points": []`.
- [ ] **T4.2 IMPL:** `Reading`, `DeviceState`, `AveragePoint`, `Averages`.

### T5: Query of the averages
- [ ] **T5.1 TEST:** With `AveragesQuery.model_validate`:
  - `{"from": 1796188800, "to": 1796275200, "bucket_s": 300}` accepted, with `from_ == 1796188800`.
  - The same values as strings (`{"from": "1796188800", "to": "1796275200", "bucket_s": "300"}`) accepted, as they arrive in a query string.
  - `{"from": 0, "to": 150000, "bucket_s": 300}` (exactly 500 buckets) accepted; `{"from": 0, "to": 150001, "bucket_s": 300}` rejected.
  - `bucket_s` `60` accepted and `59` rejected (with `from` 0 and `to` 3600).
  - `from` `-1` rejected; `to` equal to `from` rejected; `to` less than `from` rejected.
  - Each of `from`, `to`, `bucket_s` missing: rejected.
- [ ] **T5.2 IMPL:** `AveragesQuery`.

## 4. Definition of Done
- [ ] Every request and response of the spec has a model that accepts exactly the allowed values.
- [ ] The verify command passes

## 5. Blocked
Leave this section empty when writing the plan. An implementer that stops instead of guessing adds an entry in the form below. Whoever resolves the entry deletes it.
```markdown
- **Stopped at:** [Task item, e.g. T1.2]
- **Reason:** [What is unclear, missing, or failing; for a failed command, the command and its output]
- **Needs:** [The answer or change that would let the work continue]
```
