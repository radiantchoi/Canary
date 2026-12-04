# Readings Core Implementation Plan

## 1. Goal & Context
- **Goal:** Build the shared core: settings, the database connection and table, the token check, the domain exception and its 401 response, and the startup that ties them together.
- **Branch:** `feature/readings-core`
- **Scope:** `app/core/__init__.py`, `app/core/config.py`, `app/core/database.py`, `app/core/security.py`, `app/core/exceptions.py`, `app/main.py`, `.env.example`, `tests/core/` (new), `tests/test_main.py`.
- **Out of Scope:** Any file under `app/features/` or `tools/`. A connection per request and the FastAPI dependency that reads the `Authorization` header (a later round, in `app/features/readings/dependencies.py`). Endpoints.
- **References:**
  - Spec: `docs/features/Readings.md` (Storage, Configuration, Receive a Reading)
  - `docs/decisions.md`: "Settings come from two environment variables", "The token is checked before the body", "Responses of `POST /api/readings`"
  - `docs/stack/stack.md`: General Rules 3 and 4

## 2. Technical Decisions
- **Architecture:** Plain functions and one settings class. Other modules call them; nothing here knows about readings beyond the table.
- **Libraries:** None. `pydantic-settings` is already a dependency.
- **Data Model:** The `readings` table and its index, exactly as in the spec's Storage section.
- **Interfaces** (later rounds use these names):
  - `app/core/config.py`: `class Settings(BaseSettings)` with `env_prefix="CANARY_"` and `env_file=".env"`; fields `token: str` (at least 1 character, no default) and `database_path: str = "canary.sqlite3"`.
  - `app/core/database.py`: `connect(path: str) -> sqlite3.Connection`, opened with `check_same_thread=False`; `create_schema(connection: sqlite3.Connection) -> None`, which runs the spec's `CREATE TABLE` and `CREATE INDEX` with `IF NOT EXISTS`, inside `with connection:`.
  - `app/core/exceptions.py`: `class InvalidTokenError(Exception)`; `register_exception_handlers(app: FastAPI) -> None`, which answers `InvalidTokenError` with status `401`, body `{"detail": "Invalid or missing token"}`, and header `WWW-Authenticate: Bearer`.
  - `app/core/security.py`: `check_token(authorization: str | None, expected_token: str) -> None`. It returns when `authorization` equals exactly `"Bearer " + expected_token`, and raises `InvalidTokenError` otherwise. It compares the UTF-8 bytes with `secrets.compare_digest`.
  - `app/main.py`: a lifespan that creates `Settings()`, stores it as `app.state.settings`, opens the database with `connect(settings.database_path)`, runs `create_schema`, and closes that connection. `register_exception_handlers(app)` is called when the app is created.
- **Package files:** `app/core/__init__.py` holds `"""Parts shared by every feature."""`; `tests/core/__init__.py` holds `"""Tests of the shared core."""`.
- **Test isolation:** Every test that creates `Settings` or starts the app first removes `CANARY_TOKEN` and `CANARY_DATABASE_PATH` with `monkeypatch.delenv(..., raising=False)` and changes to `tmp_path` with `monkeypatch.chdir`, so no `.env` of the machine is read.

## 3. Todo List

### T1: Settings
- [x] **T1.1 TEST:** In `tests/core/test_config.py`:
  - With `CANARY_TOKEN=secret-token` and no `CANARY_DATABASE_PATH`, `Settings()` has `token == "secret-token"` and `database_path == "canary.sqlite3"`.
  - With `CANARY_TOKEN=secret-token` and `CANARY_DATABASE_PATH=/var/lib/canary/data.sqlite3`, `database_path == "/var/lib/canary/data.sqlite3"`.
  - With no `CANARY_TOKEN`, `Settings()` raises `pydantic.ValidationError`.
  - With `CANARY_TOKEN` set to the empty string, `Settings()` raises `pydantic.ValidationError`.
  - With no variables set and a file `.env` in `tmp_path` holding the line `CANARY_TOKEN=from-dotenv`, `Settings().token == "from-dotenv"`.
- [x] **T1.2 IMPL:** `Settings` as described in Interfaces.

### T2: Database connection and table
- [x] **T2.1 TEST:** In `tests/core/test_database.py`:
  - After `create_schema(connect(":memory:"))`, `sqlite_master` holds a table named `readings` and an index named `idx_readings_device_measured_at`.
  - `PRAGMA table_info(readings)` gives, in this order, (name, type, notnull): (`measured_at`, `INTEGER`, 1), (`device`, `TEXT`, 1), (`co2_ppm`, `INTEGER`, 1), (`temperature_c`, `REAL`, 1), (`humidity_percent`, `REAL`, 1), (`rssi_dbm`, `INTEGER`, 0), (`uptime_s`, `INTEGER`, 0).
  - `PRAGMA index_info(idx_readings_device_measured_at)` gives the columns `device`, `measured_at`, in this order.
  - Calling `create_schema` twice on one connection raises nothing.
  - On a file `tmp_path / "canary.sqlite3"`: `create_schema`, insert one row (`1796274300, 'living-room', 812, 23.4, 41.2, NULL, NULL`), close, `connect` again and `create_schema` again: `SELECT COUNT(*) FROM readings` is 1.
  - A connection from `connect(str(tmp_path / "canary.sqlite3"))` runs `SELECT 1` in a `threading.Thread` other than the one that opened it, and gets `1` with no `sqlite3.ProgrammingError`.
- [x] **T2.2 IMPL:** `connect` and `create_schema` as described in Interfaces. The SQL is the spec's, with `IF NOT EXISTS`.

### T3: Domain exception and its response
- [x] **T3.1 TEST:** In `tests/core/test_exceptions.py`: a `FastAPI()` app made in the test, with `register_exception_handlers(app)` and a route `GET /protected` that raises `InvalidTokenError`. `TestClient(app).get("/protected")` gives status `401`, JSON body `{"detail": "Invalid or missing token"}`, and header `WWW-Authenticate` equal to `Bearer`.
- [x] **T3.2 IMPL:** `InvalidTokenError` and `register_exception_handlers`.

### T4: Token check
- [x] **T4.1 TEST:** In `tests/core/test_security.py`, with `expected_token="secret-token"`:
  - `check_token("Bearer secret-token", "secret-token")` returns `None`.
  - Each of these raises `InvalidTokenError`: `None`; `""`; `"Bearer wrong-token"`; `"secret-token"` (no scheme); `"bearer secret-token"` (lowercase scheme); `"Bearer secret-token "` (trailing space); `"Bearer 비밀"` (non-ASCII, which must raise `InvalidTokenError`, not `TypeError`).
- [x] **T4.2 IMPL:** `check_token` as described in Interfaces.

### T5: Startup
- [x] **T5.1 TEST:** In `tests/test_main.py`, keeping `test_app_is_created`:
  - With `CANARY_TOKEN=secret-token` and `CANARY_DATABASE_PATH` set to `tmp_path / "canary.sqlite3"`, entering `with TestClient(app):` creates that file, the file holds the table `readings`, and inside the block `app.state.settings.token == "secret-token"`.
  - With no `CANARY_TOKEN`, entering `with TestClient(app):` raises `pydantic.ValidationError`.
  - `InvalidTokenError` is a key of `app.exception_handlers`.
- [x] **T5.2 IMPL:** The lifespan and the handler registration in `app/main.py`, as described in Interfaces.

### T6: `.env.example`
- [x] **T6.1 CHANGE:** Create `.env.example` with exactly these two lines: `CANARY_TOKEN=` and `CANARY_DATABASE_PATH=canary.sqlite3`.
- [x] **T6.2 VERIFY:** `git check-ignore .env.example` prints nothing (the file is tracked), and `scripts/verify` passes.

## 4. Definition of Done
- [x] The server started with `CANARY_TOKEN` set creates the database file with the `readings` table; started without it, it does not start.
- [x] The verify command passes

## 5. Blocked
Leave this section empty when writing the plan. An implementer that stops instead of guessing adds an entry in the form below. Whoever resolves the entry deletes it.
```markdown
- **Stopped at:** [Task item, e.g. T1.2]
- **Reason:** [What is unclear, missing, or failing; for a failed command, the command and its output]
- **Needs:** [The answer or change that would let the work continue]
```
