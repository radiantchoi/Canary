# Readings Endpoints Implementation Plan

## 1. Goal & Context
- **Goal:** Serve the three endpoints of Readings: `POST /api/readings`, `GET /api/devices`, `GET /api/devices/{device}/averages`.
- **Branch:** `feature/readings-endpoints`
- **Scope:** `app/features/readings/service.py`, `app/features/readings/dependencies.py`, `app/features/readings/router.py`, `app/main.py` (include the router), `tests/readings/test_service.py`, `tests/readings/test_router.py`.
- **Out of Scope:** Changes to `schemas.py`, `repository.py`, `aggregation.py`, `verdict.py`, and `app/core/`; if one seems needed, stop as Blocked. The dashboard. Running `tools/simulate.py` against the server (the head does it after integration).
- **References:**
  - Spec: `docs/features/Readings.md` (API Interface, Service Flow)
  - `docs/decisions.md`: "The token is checked before the body", "Responses of `POST /api/readings`", "Query API of Readings", "The body of a reading is validated with strict types"
  - `docs/stack/stack.md`: General Rules 2, 3, 4, 6
  - Code: `app/core/` (`Settings`, `connect`, `check_token`), `app/features/readings/` (`schemas.py`, `repository.py`, `aggregation.py`, `verdict.py`)

## 2. Technical Decisions
- **Architecture:** `router.py` → `service.py` → `repository.py`, `aggregation.py`, `verdict.py`, `schemas.py`. The service takes the connection and the server's time as arguments, so it is tested without HTTP. Endpoints that touch the database are plain `def`.
- **Libraries:** None.
- **Data Model:** No change.
- **Interfaces:**
  - `service.py`:
    - `receive_reading(connection: sqlite3.Connection, request: ReadingRequest, now: int) -> Reading`: `measured_at` is the request's, or `now` when the request has none; stores the reading with `insert_reading` and returns it.
    - `list_devices(connection: sqlite3.Connection, now: int) -> list[DeviceState]`: one item per item of `latest_readings`, in its order. `ventilation_needed` is `verdict.ventilation_needed` of the device's value in `latest_co2_outside_band(connection, verdict.VENTILATION_NOT_NEEDED_UP_TO_PPM, verdict.VENTILATION_NEEDED_FROM_PPM)` (`None` when the device has no key); `stale` is `verdict.is_stale(latest.measured_at, now)`; `outside_accuracy_range` is `verdict.outside_accuracy_range(latest.co2_ppm, latest.temperature_c)`.
    - `device_averages(connection: sqlite3.Connection, device: str, query: AveragesQuery) -> Averages`: `average_per_bucket` with the query's values.
  - `dependencies.py`:
    - `get_settings(request: Request) -> Settings`: `request.app.state.settings`.
    - `get_connection(...)`: a generator dependency that opens `connect(settings.database_path)`, yields it, and closes it after the request.
    - `require_token(...) -> None`: reads the `Authorization` header (optional) and calls `check_token` with `settings.token`.
    - `get_now() -> int`: `int(time.time())`. Tests replace it through `app.dependency_overrides`.
  - `router.py`: `router = APIRouter(prefix="/api")` with the three endpoints. `POST /readings` has `status_code=201`, `response_model` `Reading`, and `require_token` as a dependency of the route, so the token is checked before the body. The averages endpoint takes `device` as a path parameter typed `DeviceName`, and the query as `Annotated[AveragesQuery, Query()]`. The read endpoints take no token.
  - `app/main.py`: `app.include_router(router)`.
- **Checked by the head** (FastAPI 0.165.0, 2026-12-05): with the token as a route dependency, a wrong token and a wrong body give `401`; a right token and a wrong body give `422`. A query model with `Query()` answers its validator's errors and a path that breaks `DeviceName` with `422`, and reads `from` through the alias.
- **In the tests:**
  - `NOW = 1796275200` (a multiple of 300). `AUTH = {"Authorization": "Bearer secret-token"}`. "The example" is the spec's request body: `{"device": "living-room", "co2_ppm": 812, "temperature_c": 23.4, "humidity_percent": 41.2, "rssi_dbm": -58, "uptime_s": 86400, "measured_at": 1796274300}`.
  - Service tests: a fixture gives `connect(":memory:")` after `create_schema`; readings are stored with `receive_reading`.
  - Router tests: a fixture removes `CANARY_TOKEN` and `CANARY_DATABASE_PATH`, changes to `tmp_path`, sets `CANARY_TOKEN=secret-token` and `CANARY_DATABASE_PATH` to `tmp_path / "canary.sqlite3"`, sets `app.dependency_overrides[get_now] = lambda: NOW`, yields the client of `with TestClient(app) as client`, and clears `app.dependency_overrides` afterwards. Readings are stored with `client.post("/api/readings", json=..., headers=AUTH)`.
  - "Post `device` `co2` at `t`" means posting `{"device": device, "co2_ppm": co2, "temperature_c": 23.4, "humidity_percent": 41.2, "measured_at": t}` unless other values are given.
  - Ruff allows at most 5 parameters per function, test helpers included: pass several values as one tuple or dict when a helper needs more.

## 3. Todo List

### T1: The service
- [x] **T1.1 TEST:** In `tests/readings/test_service.py`:
  - `receive_reading` of the example without `measured_at`, with `now=NOW`: returns a `Reading` equal to the example with `measured_at == NOW`; `latest_readings(connection)` is `[that Reading]`.
  - `receive_reading` of the example, with `now=NOW`: `measured_at` stays `1796274300`.
  - `list_devices(connection, NOW)` on an empty table is `[]`.
  - Stored `living-room` 1200 at `NOW - 300` and 900 at `NOW - 240`, and `bedroom` 380 at `NOW - 120` with `temperature_c` 65.0: `list_devices(connection, NOW)` is two items, first `bedroom` (`ventilation_needed` false, `stale` false, `outside_accuracy_range` `["co2_ppm", "temperature_c"]`, `latest` the stored bedroom reading), then `living-room` (`ventilation_needed` true, `stale` false, `outside_accuracy_range` `[]`, `latest` co2 900 at `NOW - 240`).
  - Stored `living-room` 812 at `NOW - 601`: `stale` true; at `NOW - 600` instead: `stale` false.
  - Stored `living-room` 700 at `NOW - 60`, then 1200 at `NOW - 300` (stored late): `ventilation_needed` false, `latest.co2_ppm == 700`.
  - Stored `living-room` 900 at `NOW - 60` only: `ventilation_needed` false (no verdict yet).
  - Stored `living-room` (800, 20.0, 40.0) at `NOW - 600`, (900, 22.0, 42.0) at `NOW - 540`, (1000, 24.0, 50.0) at `NOW - 300`, and `bedroom` 2000 at `NOW - 600`: `device_averages(connection, "living-room", AveragesQuery.model_validate({"from": NOW - 600, "to": NOW, "bucket_s": 300}))` equals `Averages(device="living-room", bucket_s=300, points=[AveragePoint(start=NOW - 600, co2_ppm_avg=850.0, temperature_c_avg=21.0, humidity_percent_avg=41.0, count=2), AveragePoint(start=NOW - 300, co2_ppm_avg=1000.0, temperature_c_avg=24.0, humidity_percent_avg=50.0, count=1)])`.
  - `device_averages` for `kitchen` on the same data gives `points == []`.
- [x] **T1.2 IMPL:** `service.py`.

### T2: Receive a Reading over HTTP
- [x] **T2.1 TEST:** In `tests/readings/test_router.py`:
  - `POST /api/readings` with the example and `AUTH`: `201`, and the JSON body equals the example.
  - The example without `measured_at`, with `AUTH`: `201`, body equal to the example with `measured_at == NOW`.
  - Without the header: `401` with body `{"detail": "Invalid or missing token"}`. With `Bearer wrong-token`: `401`. With `Bearer wrong-token` and the body `{}`: `401`, not `422`.
  - With `AUTH`: the example without `co2_ppm` gives `422`; with `co2_ppm` `"812"` gives `422`; with `measured_at` `int(time.time()) + 3600` gives `422`; the body `not json` sent as `application/json` gives `422`.
  - After all the failing requests above, `GET /api/devices` gives `[]`: nothing was stored.
- [x] **T2.2 IMPL:** `dependencies.py`, the `POST` endpoint in `router.py`, and `app.include_router(router)` in `app/main.py`.

### T3: List the Devices over HTTP
- [x] **T3.1 TEST:**
  - No readings: `GET /api/devices` (no header) gives `200` and `[]`.
  - Posted `living-room` 1200 at `NOW - 300` and 1042 at `NOW - 240` with `rssi_dbm` -58 and `uptime_s` 86400: `GET /api/devices` with no header gives `200` and exactly `[{"device": "living-room", "ventilation_needed": true, "stale": false, "outside_accuracy_range": [], "latest": {"device": "living-room", "co2_ppm": 1042, "temperature_c": 23.4, "humidity_percent": 41.2, "rssi_dbm": -58, "uptime_s": 86400, "measured_at": NOW - 240}}]`.
  - Posted `living-room` 812 at `NOW - 601`, and `bedroom` 380 at `NOW - 60`: items in the order `bedroom`, `living-room`; `bedroom` has `outside_accuracy_range == ["co2_ppm"]` and `stale` false; `living-room` has `stale` true; a reading with no `rssi_dbm` gives `"rssi_dbm": null` in `latest`.
- [x] **T3.2 IMPL:** The `GET /api/devices` endpoint.

### T4: Averages of a Device over HTTP
- [x] **T4.1 TEST:** With the readings of T1's averages scenario posted:
  - `GET /api/devices/living-room/averages?from={NOW - 600}&to={NOW}&bucket_s=300` (no header) gives `200` and exactly `{"device": "living-room", "bucket_s": 300, "points": [{"start": NOW - 600, "co2_ppm_avg": 850.0, "temperature_c_avg": 21.0, "humidity_percent_avg": 41.0, "count": 2}, {"start": NOW - 300, "co2_ppm_avg": 1000.0, "temperature_c_avg": 24.0, "humidity_percent_avg": 50.0, "count": 1}]}`.
  - The same for `kitchen`: `200` with `"points": []`.
  - Each of these gives `422`: no `bucket_s`; `bucket_s=59`; `from` equal to `to`; `from=0&to=150001&bucket_s=300`; `from=-1`; `from=abc`; the device `Living-Room`; the device `a` repeated 33 times.
- [x] **T4.2 IMPL:** The averages endpoint.
- [x] **T4.3 REFACTOR:** If the router tests repeat the posting of readings, share it in a helper of the test file.

## 4. Definition of Done
- [x] A device can send a reading with the token, and anyone in the home network can read the devices' states and their averages, as the spec describes.
- [x] The verify command passes

## 5. Blocked
Leave this section empty when writing the plan. An implementer that stops instead of guessing adds an entry in the form below. Whoever resolves the entry deletes it.
```markdown
- **Stopped at:** [Task item, e.g. T1.2]
- **Reason:** [What is unclear, missing, or failing; for a failed command, the command and its output]
- **Needs:** [The answer or change that would let the work continue]
```
