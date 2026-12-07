# Stack: Python + FastAPI

## Tech Stack
- **Core:** Python 3.13, managed with uv. FastAPI, served by uvicorn with one worker. Pydantic 2 and pydantic-settings. Exact versions are in `uv.lock`.
- **Database:** SQLite, through the standard library's `sqlite3`. No ORM.
- **Dashboard:** static HTML, CSS, and JavaScript, served by the same server. The browser draws the graphs from the API, with uPlot, whose files are kept in the repository.
- **Tools:** Ruff for linting and formatting, mypy in strict mode, pytest with `httpx2` for the test client. Node 24 and its built-in test runner for the dashboard's JavaScript, with no npm packages and no JavaScript linter.
- **Runtime target:** a Raspberry Pi 1 Model B (ARMv6, 32-bit) with 512 MB of memory, reachable only inside the home network. Development and verification happen on other machines. No development tools go on the Pi.

## Project Structure
```text
Canary/                               # Repository root
├── app/                              # Main application package
│   ├── core/                         # Shared by every feature
│   │   ├── config.py                 # Settings from environment variables: token, database path
│   │   ├── database.py               # sqlite3 connection; creates the table at startup
│   │   ├── security.py               # Bearer token check
│   │   └── exceptions.py             # Domain exceptions and their HTTP responses
│   │
│   ├── features/                     # One folder per feature
│   │   ├── readings/
│   │   │   ├── schemas.py            # Request and response models, with the allowed values
│   │   │   ├── repository.py         # SQL that stores and reads readings
│   │   │   ├── aggregation.py        # SQL that aggregates readings
│   │   │   ├── verdict.py            # Ventilation verdict
│   │   │   ├── service.py            # The flow that joins the four above
│   │   │   ├── dependencies.py       # Dependencies injected into the router
│   │   │   └── router.py             # API endpoints
│   │   └── dashboard/
│   │       ├── router.py             # Serves the page
│   │       └── static/               # HTML, JavaScript, CSS; logic.js holds what is tested; vendor/ holds uPlot
│   │
│   └── main.py                       # Entry point (app init, router inclusion)
│
├── tests/                            # Test suite, mirroring the features: test_*.py for pytest, *.test.js for Node
│   ├── core/
│   ├── readings/
│   ├── dashboard/
│   └── tools/
├── tools/
│   └── simulate.py                   # Sends readings in place of the sensor
├── .claude/                          # Claude Code project settings
├── .codex/                           # Codex project settings
├── docs/                             # Project documents (listed in docs/workflow.md)
├── orchestration/                    # How the head and the hands are run with Paseo
├── scripts/                          # verify (every check a change must pass) and integrate
├── .env.example                      # Names of the settings, without the token
├── pyproject.toml                    # Dependencies, Ruff rules and thresholds, mypy and pytest settings
├── uv.lock                           # Locked dependency versions
├── AGENTS.md                         # Index: imports docs/workflow.md and docs/stack/
├── README.md                         # Project overview for humans
└── plan.md                           # Current implementation plan (source of truth for tasks)
```
Validation, storage, aggregation, and the verdict each have their own file so that units of work on them do not change the same file. Dependencies flow from `router.py` to `service.py` to the four files below it, and from any feature to `core/`. The dashboard uses the API of readings, never its code.

## Commands
Use these exact commands. Do not guess alternatives.
- **Install:** `uv sync`
- **Build:** none. There is no build step.
- **Test (all):** `uv run pytest && node --test "tests/**/*.test.js"`
- **Test (single):** `uv run pytest tests/readings/test_verdict.py::test_name`, or `node --test tests/dashboard/logic.test.js` for JavaScript
- **Lint / Format:** `uv run ruff check --fix . && uv run ruff format .`
- **Typecheck:** `uv run mypy`
- **Verify:** `scripts/verify` *(the single entry point: it runs every check a change must pass, from a fresh checkout. The integration command and the automatic verification run it.)*
- **Run app:** `uv run uvicorn app.main:app` *(used to verify visual work, at `http://127.0.0.1:8000`)*

## General Rules
**1. Standards & Style**
- Use Ruff for linting and formatting. It covers [PEP 8](https://peps.python.org/pep-0008/) and import sorting.
- Manage dependencies with uv and `pyproject.toml`.
- **Readability first:** Prefer the form that reads best. Use what Python 3.13 offers where it helps.
- **Type aliases:** Declare them with the `type` statement.
- **Docstrings:** Write Google-style docstrings for all public modules, functions, and classes.
- **Explicit over implicit:** Do not rely on module-level mutable state or implicit globals.

**2. Type Hints & Validation**
- **Type hints everywhere:** All function parameters and return values have type hints, using modern syntax (e.g. `str | None`, `list[int]`).
- mypy runs in strict mode.
- **Schema vs. row separation:** Every endpoint declares its response with a Pydantic schema (`response_model` or return type). Never return a database row as the response.

**3. FastAPI Architecture**
- **Dependency injection:** Provide the database connection, the token check, and services through dependencies. Do not create connections or clients at module level.
- **Sync endpoints:** `sqlite3` blocks, so an endpoint that touches the database is a plain `def`; FastAPI runs it in a thread pool. Never call blocking I/O inside `async def`, because it stalls the whole event loop. The one exception is the lifespan, which Starlette requires to be async: it may block, because it runs before any request is served.
- **Error handling:** Raise domain exceptions defined in `core/exceptions.py`, and convert them to HTTP responses with registered exception handlers. Do not return error dictionaries from endpoints.

**4. Database**
- **Where SQL lives:** in a feature's `repository.py` and `aggregation.py`, and in `core/database.py` for the schema. Nowhere else.
- **Parameters:** Pass values with `?` placeholders. Never build SQL with string formatting.
- **Aggregate in SQL:** Let SQLite group and summarize. Do not load rows to aggregate them in Python.
- **Connections:** One connection per request, never shared between requests. Open it with `check_same_thread=False`, because FastAPI may run a dependency and its endpoint on different threads.
- **Transactions:** Write inside `with connection:`, so a change commits or rolls back as one.

**5. Runtime Constraints**
The server must run on the Raspberry Pi 1 described in Tech Stack.
- One uvicorn worker. Do not add background workers or process pools.
- The server sends data; the browser draws. Do not render graphs or images on the server.
- A dependency that needs compiling may be added only if [piwheels](https://www.piwheels.org/) has an ARMv6 build of it for Python 3.13.
- Keep memory use small: read only the rows a response needs.

**6. Testing**
- Use pytest.
- Keep services testable without HTTP by passing their dependencies explicitly.
- Give each test its own database: in memory or in a temporary folder.
- The dashboard's JavaScript keeps what it computes in functions that touch neither the document nor the network, so that Node can test them without a browser.

**7. Lint Enforcement (Ruff)**
These rules are enabled, with their thresholds, in `pyproject.toml`:
- Size and complexity: `C901`, `PLR0912`, `PLR0913`, `PLR0915`
- Types and docs: `ANN` (missing annotations), `D` with the Google convention
- Imports: `I` (import sorting)
