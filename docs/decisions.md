# Decisions
Entries only. See `docs/records.md` for when to add an entry and its format.

## Provisional

## Entries

### 2026-12-07 A head works in the main checkout, and `report/` stays there
- **Decision:** With Paseo, a head works in the repository's main checkout, and no worktree is made for it. While a head or a chain of heads runs, the human does not work on a branch there; to work there, the human tells the head to end after its round. `report/` stays in the main checkout, where a head can read it.
- **Reason:** A worktree kept for heads is one more directory outside the project, and the main checkout is never a hand's. `scripts/integrate --new-branch head/…` refuses a checkout with changes, so a head that starts on someone else's changes stops at its first step without a human watching. The human accepted that the reason given on 2026-12-03, that an ignored folder does not appear in worktrees, no longer holds for a head; it still holds for a hand.
- **Context:** A discussion with the human about where a head works, and the template's changes `b34f3da`, `ecb6b6c`, and `0731483`; applied here by `feature/template-head-main-checkout`.
- **Alternatives:** A worktree kept for heads outside the project; a worktree for heads in an ignored folder inside the project; a head that writes its records without a checkout; moving `report/` outside the repository.

### 2026-12-05 A plan's test uses only what is already built
- **Decision:** A TEST item of a plan checks only what its own IMPL item or an earlier item builds. In `feature/readings-endpoints`, the check that a rejected reading is not stored stays where the hand moved it, with T3.1, as `test_a_rejected_reading_is_not_stored`.
- **Reason:** T2.1 asked for `GET /api/devices`, which only T3.2 builds, so the plan could not be followed as written. The check is in place, and the rule keeps later plans followable as written.
- **Alternatives:** Accepting the move with no rule; treating it as a step at which a hand should stop as Blocked.

### 2026-12-05 The simulation script works against the real server
- **Decision:** `tools/simulate.py` is the way to fill a running server with readings; no change to the script or the server is needed.
- **Reason:** Run against the server of `develop`, `backfill` and `live` stored every reading they sent, and the query endpoints answered from them.
- **Verified:** On 2026-12-05 on the Mac, on `develop` `ffe17aa`, with `uv run uvicorn app.main:app --port 8765` and a new database: `backfill --days 1` sent 1,441 readings per device in 3 seconds and exited 0; `live --interval 30`, stopped by `timeout` after 75 seconds, added 3 per device. The table then held 1,444 rows for each of `living-room` and `bedroom`, every one with `measured_at`. `GET /api/devices` gave both devices, not stale; `GET /api/devices/living-room/averages` over the last 24 hours with `bucket_s=300` gave 289 points. Every request was answered with `201` or `200`.

### 2026-12-05 A plan names no function with more than five parameters
- **Decision:** The helper `store(connection, device, measured_at, (co2_ppm, temperature_c, humidity_percent))` in `tests/readings/test_aggregation.py` stays as the hand wrote it. A plan does not name a function, test helpers included, with more than five parameters, Ruff's `max-args`.
- **Reason:** The plan gave the helper six parameters, which `PLR0913` rejects, so it could not be followed as written. The tuple reads clearly and keeps the lint rule.
- **Alternatives:** Storing the test rows through `insert_reading`, which ties the tests of aggregation to the repository.

### 2026-12-05 mypy runs with the Pydantic plugin
- **Decision:** `[tool.mypy]` in `pyproject.toml` has `plugins = ["pydantic.mypy"]`, and the `type: ignore[call-arg]` comments on `Settings()` calls go.
- **Reason:** Without the plugin, mypy reads `Settings()` as missing the required `token`, which comes from the environment, and every call needs a `type: ignore`. More calls come with the endpoints. The plugin ships with Pydantic, so no dependency changes.
- **Alternatives:** Keeping a `type: ignore` on every call.
- **Verified:** On 2026-12-05 with mypy 2.4.1 and Pydantic 2.14.4, a copy of `develop` (`b5803ae`) with the plugin on and every `type: ignore[call-arg]` removed passed `mypy --strict` with no issues in 25 source files.

### 2026-12-05 The lifespan may block
- **Decision:** The lifespan in `app/main.py` calls `connect` and `create_schema` directly, inside `async def`. General Rule 3 of `docs/stack/stack.md` names the lifespan as the one exception to the rule against blocking I/O inside `async def`.
- **Reason:** Starlette requires the lifespan to be async, and it runs once, before any request is served, so blocking stalls nothing. The code stays plain.
- **Alternatives:** Running the setup with `run_in_threadpool`, which adds code for no gain at startup.

### 2026-12-05 The body of a reading is validated with strict types
- **Decision:** `ReadingRequest` validates in Pydantic's strict mode. An integer field accepts only a JSON integer, so `"812"`, `812.0`, and `true` are rejected with `422`. A number field accepts an integer or a float, but not a string or `true`. Query parameters are not strict, because they arrive as strings. Fields the spec does not name are ignored.
- **Reason:** The devices and the simulation script send numbers as numbers, so nothing is lost, and `true` is never stored as 1 ppm.
- **Alternatives:** Pydantic's default lax mode, which turns `"812"` and `812.0` into 812 and `true` into 1.
- **Verified:** On 2026-12-05 with Pydantic 2.14.4: in lax mode `"812"`, `812.0`, and `true` were accepted for an `int` field; in strict mode all three were rejected, and `23` was accepted for a `float` field as `23.0`.

### 2026-12-05 `verdict.py` judges stale and the accuracy range too
- **Decision:** `app/features/readings/verdict.py` holds every judgment of a device's state, as pure functions on plain values: the ventilation verdict, `stale`, and `outside_accuracy_range`, with their thresholds. It imports nothing from the project.
- **Reason:** `service.py` stays a flow that joins the parts, and the judgments are tested without a database or schemas.
- **Alternatives:** `stale` and `outside_accuracy_range` in `service.py`.

### 2026-12-05 Tests of `app/core/` go in `tests/core/`
- **Decision:** `tests/` gets a `core/` folder for the tests of `app/core/`, next to `readings/`, `dashboard/`, and `tools/`.
- **Reason:** The tests mirror the code, and `app/core/` is shared by every feature, so its tests belong to none of them.

### 2026-12-05 The simulation script: backfill and live
- **Decision:** `tools/simulate.py` belongs to the Readings spec. `backfill --days N` fills the past with readings that carry `measured_at`; `live` sends one reading for each device every interval until stopped. Both take `--url`, `--device`, `--interval`, and `--seed`, and read the token from `CANARY_TOKEN`. A reading is computed from the seed, the device, and the time alone; its CO2 crosses 800 and 1000 both ways within a day. The script sends with the standard library.
- **Reason:** A graph needs days of data at once, and the cards need readings that keep coming. A CO2 that crosses both thresholds lets the verdict be seen changing. Readings that depend only on their inputs can be tested, and no dependency is added for a tool.
- **Alternatives:** One mode only; values drawn at random on each run; sending with the test client's HTTP library.

### 2026-12-05 A device sends a reading every 60 seconds
- **Decision:** A device sends one reading every 60 seconds. The server does not enforce the interval. The 600 seconds after which a device is stale stay: ten readings in a row must be missed.
- **Reason:** The CO2 of a room changes over minutes, although the SCD41 has a new value every 5 seconds. One device stores 1,440 rows a day, and a 5-minute bucket of the 24-hour graph holds 5 readings.
- **Alternatives:** Every 5 seconds, as often as the sensor measures; every 5 minutes.

### 2026-12-05 Settings come from two environment variables
- **Decision:** The server reads `CANARY_TOKEN` and `CANARY_DATABASE_PATH` from the environment, and from a `.env` file in the folder it is started in. The token has no default: without it the server does not start. The database path defaults to `canary.sqlite3`. `.env.example` is committed with both names and no token. The address and the port are options of the command that runs the server.
- **Reason:** The repository is public, so a default token would be a known token on any server started without configuration. `.env` is already ignored by git and closed to the agents.
- **Alternatives:** A default token for development; a configuration file in the repository.

### 2026-12-05 The dashboard's logic is tested with Node's test runner
- **Decision:** What the dashboard computes is in `static/logic.js`, functions that touch neither the document nor the network. Its tests are `tests/dashboard/*.test.js`, run by `node --test "tests/**/*.test.js"`, which `scripts/verify` now runs after pytest. No npm package and no `package.json` are used, and JavaScript has no linter. `scripts/verify` does not install Node: the machine must have it. The rest of the page's script stays visual work, checked by a person.
- **Reason:** A hand's work is reviewed by its tests. Without a test tool for JavaScript, the page's logic would reach `develop` with only a person's look at the screen as its check.
- **Alternatives:** Checking all of the page by eye; a browser test tool driven from pytest, which needs a browser on every machine that verifies.
- **Verified:** On 2026-12-05 on the Mac with Node 24.23.0, a test file imported a browser module with `import`/`export` and passed with no `package.json`; with no test file matching, `node --test "tests/**/*.test.js"` exits 0. Read from the list of the hosted runner image 20261129.15: Node.js 24.22.3.

### 2026-12-05 The graphs are drawn with uPlot, kept in the repository
- **Decision:** The dashboard draws its graphs with uPlot 1.6.32. Its script, its style sheet, and its license are committed under `app/features/dashboard/static/vendor/`, unchanged. The page loads nothing from another server.
- **Reason:** uPlot is made for time series and takes the time in unix seconds, which is what the API returns. It is two files (51 KB and 2 KB) with no dependency and needs no build step. Computing ticks and time labels by hand is fiddly code that tests catch poorly, in a part a person has to check by eye. The server is used only inside the home network, so a file from a CDN might not load.
- **Alternatives:** Chart.js 4.6.2 (213 KB, one dependency, and an adapter for a time axis); drawing SVG by hand, with no library.
- **Verified:** Read on 2026-12-05 from the npm registry: uPlot 1.6.32, MIT, no dependencies, published 2025-03-14; `uPlot.iife.min.js` is 51,081 bytes and `uPlot.min.css` 1,857 bytes. Not yet drawn with.

### 2026-12-05 The dashboard is one page of device cards and graphs
- **Decision:** The dashboard is a single page at `/`. A card for each device shows one status (ventilation needed, not needed, or data lost when the device is stale), the latest values, a mark on values outside the accuracy range, and when the reading was measured. Below, three graphs (CO2 with lines at 800 and 1000, temperature, humidity) show the selected device over 24 hours, 7 days, or 30 days. The page asks the API again every 60 seconds. Its text is in Korean, and its layout is one column made for a phone. `docs/features/Dashboard.md` holds the details.
- **Reason:** The people in the home look at it to learn one thing, whether to open a window, mostly on a phone. A stale device must not show an old verdict as current. The three ranges fit the 500 buckets of a response (288, 336, and 360). Everything on the page comes from the query API as it is.
- **Alternatives:** Several devices in one graph; thresholds and ranges that can be changed on the page. Left out: exporting data and notifications.

### 2026-12-05 What Readings leaves out
- **Decision:** Readings does not delete old readings, does not accept several readings in one request, does not reject a reading that repeats a stored `device` and `measured_at`, and sends no notifications. The Out of Scope section of `docs/features/Readings.md` lists them, with what the query API left out.
- **Reason:** An implementer must not add them unasked. At one reading a minute, two devices store about a million rows a year, which SQLite holds without deleting for now.

### 2026-12-05 The token is checked before the body
- **Decision:** `POST /api/readings` checks the token first. A request with a wrong token and a wrong body is answered with `401`.
- **Reason:** A request without the token learns nothing about what a valid body looks like.

### 2026-12-05 The server names the values outside the accuracy range
- **Decision:** Each item of `GET /api/devices` has `outside_accuracy_range`: the names of the fields of the latest reading whose value is outside the range in which the SCD41 specifies its accuracy (`co2_ppm` 400 to 5000, `temperature_c` -10 to 60). The server judges this when it builds the response; the ranges are only in the server's code. The dashboard marks the named values and knows no range. The verdict uses such a value like any other, and the averages do not mark it.
- **Reason:** Validation accepts everything the sensor can report, and judging a value inaccurate is the application's job. With the ranges on the server, what is known about the sensor is in one place. The verdict does not change: below 400 is "not needed" and above 5000 is "needed" in any case. Marking single values inside an average would complicate the response, and a value that stands out is visible in a graph.
- **Alternatives:** The dashboard holds the ranges and judges; a mark on each bucket of the averages; leaving such a reading out of the verdict.

### 2026-12-05 A device whose readings stopped is marked stale
- **Decision:** Each item of `GET /api/devices` has `stale`, true when the device's latest reading is more than 600 seconds older than the server's time. `ventilation_needed` still gives the last verdict; the dashboard shows a stale device as having lost its data instead of showing that verdict. The 600 seconds are a first value, to be corrected once the interval at which a device sends is decided.
- **Reason:** When a device loses power or Wi-Fi, its last verdict would otherwise stay on the screen as if it were current. The server judges it because `measured_at` is in most cases the server's own time, and a browser's clock can differ from it.
- **Alternatives:** The dashboard compares `measured_at` with the browser's clock; the verdict of a stale device becomes a third value, "unknown".

### 2026-12-05 Query API of Readings
- **Decision:** Two endpoints read the data. `GET /api/devices` returns each device's latest reading and its ventilation verdict. `GET /api/devices/{device}/averages` returns one device's readings averaged per bucket of time, with `from`, `to`, and `bucket_s` chosen by the caller and at most 500 buckets in a response. Neither needs a token. The verdict is computed when asked for and is not stored. A device name without readings gives an empty result, not an error. `docs/features/Readings.md` holds the details.
- **Reason:** The dashboard is a static page in a browser, so a token in it would be readable in the page source; the server is reachable only inside the home network, and reading changes nothing. The length of a bucket depends on what a screen shows, and the limit of 500 protects the memory of the Pi. A computed verdict keeps the database at one table and stays right when a reading with an earlier `measured_at` is stored late. A device exists only as its readings, so there is nothing to check a name against.
- **Alternatives:** A token on the read endpoints; ranges fixed by the server, such as the last 24 hours; a stored verdict per device; `404` for a device name without readings. Left out for now: stored readings without averaging, the lowest and highest value of a bucket, and deleting or renaming a device.
- **Verified:** On 2026-12-05 on the Mac with SQLite 3.53.1, on a table of 2 devices with one reading a minute for 30 days (86,400 rows): the verdict from one query matched the rule followed reading by reading at all 1,440 sampled times; averaging 24 hours into 289 buckets took 0.4 ms, 7 days into 337 buckets 1.3 ms, and 30 days into 361 buckets 7.5 ms. Both queries use the index on `(device, measured_at)`. Not measured on the Pi.

### 2026-12-05 Wait up to 5 minutes for the verification of `develop`
- **Decision:** After an integration, an agent waits up to 5 minutes for the automatic verification of `develop`. `AGENTS.md` holds the value.
- **Reason:** The first run took 18 seconds. The margin covers a test suite that grows and a queue on the hosted runners.
- **Alternatives:** 10 minutes, the value set before a run had been timed.
- **Verified:** On 2026-12-05, run 47361535992 on `develop` took 18 seconds from its creation to its end, about 10 of them in `scripts/verify`.

### 2026-12-05 `main` and `develop` are protected by rulesets
- **Decision:** The remote has two branch rulesets, both active and with an empty bypass list. `main`: changes only through a pull request, the check `verify` must pass, no deletion, no force push, and 0 required approvals. `develop`: no deletion and no force push, nothing else.
- **Reason:** `main` changes only through a pull request, and nothing local enforces that. The human is the only reviewer, and an author cannot approve their own pull request. `scripts/integrate` pushes to `develop` directly.
- **Verified:** On 2026-12-05, a direct push of an empty commit to `main` was refused with GH013 ("Changes must be made through a pull request", "Required status check \"verify\" is expected"). Both rulesets report that the current user can never bypass them.

### 2026-12-03 The stack rules hold no library usage
- **Decision:** The General Rules of `docs/stack/stack.md` hold settled standards, what this project decided, and pitfalls that were checked directly. How to use a library or a tool is not written there. Removed for this: the rule on which Pydantic classes to use, the form of a dependency declaration, and how to test endpoints with the test client. The rule to open the connection with `check_same_thread=False` stays, as a checked pitfall.
- **Reason:** Usage goes stale quickly, and the official documentation of a library is more accurate. The stack's example this document started from was changed the same way.
- **Verified:** On 2026-12-03 with FastAPI 0.165.0 on Python 3.13.14, 200 requests were sent from 16 threads to a `def` endpoint whose `def` dependency opens a `sqlite3` connection. With the default `check_same_thread`, 178 were answered with 500, each one where the endpoint ran on another thread than the dependency. With `check_same_thread=False`, all 200 were answered with 200.

### 2026-12-03 Stack set up as Python + FastAPI, with changes from the stack's example
- **Decision:** The stack document is `docs/stack/stack.md`. Against the example it started from: the SQLAlchemy rules are replaced by the Database rules; a Runtime Constraints section holds the Raspberry Pi 1 premise; the test client uses `httpx2`; the type checker is mypy in strict mode; the workflow file uses `actions/checkout@v7`. The lint rules and thresholds are the example's.
- **Reason:** The example was reviewed against the current releases before use. Starlette 1.10.0 warns that `httpx` with its test client is deprecated and looks for `httpx2` first. `actions/checkout` is at v7; the example had v4.
- **Verified:** On 2026-12-03 on the Mac, `scripts/verify` passed from the project folder with Python 3.13.14, FastAPI 0.165.0, Pydantic 2.14.4, Ruff 0.17.6, mypy 2.4.1, pytest 9.2.0, and `httpx2` 2.17.0. On 2026-12-05 the first run on `develop` passed on GitHub's hosted runner (image `ubuntu-26.04` 20261129.15.1) with CPython 3.13.18.

### 2026-12-03 Python 3.13
- **Decision:** The project is written for and run on Python 3.13 (`requires-python = ">=3.13"`). Use what it offers where it reads better, such as `type` statements for type aliases. If the Pi turns out unable to run it, the code is reworked for 3.11 then.
- **Reason:** Readability matters most, and a `type` statement shows at first sight that a name is a type. It also names the type in the API documentation FastAPI generates. Deciding now and fixing later if needed costs less than settling every case in advance.
- **Alternatives:** Python 3.11, the lowest version the Pi could have; writing for 3.11 while running on 3.13, checked by a second test run.
- **Verified:** On 2026-12-03 on Python 3.13.14 with Pydantic 2.14.4 and FastAPI 0.165.0, fields typed with `type X = Annotated[int, Field(...)]` enforced their ranges, and `mypy --strict` 2.4.1 and Ruff 0.17.6 passed. Raspberry Pi OS based on Debian 13 lists all models as compatible, and piwheels has ARMv6 builds for Python 3.13. Whether that OS runs well on the Pi was not checked.

### 2026-12-03 Project structure
- **Decision:** Code lives in `app/`, with shared parts in `app/core/` (`config.py`, `database.py`, `security.py`, `exceptions.py`) and one folder per feature in `app/features/`. `readings/` holds `schemas.py`, `repository.py`, `aggregation.py`, `verdict.py`, `service.py`, `dependencies.py`, and `router.py`. `dashboard/` holds `router.py` and `static/`. Tests mirror the features in `tests/`. The simulation script is `tools/simulate.py`. The stack document's Project Structure shows the tree.
- **Reason:** It follows the stack's feature folders. There is no `models.py` because SQLAlchemy is not used; `core/database.py` creates the table with SQL. Validation, storage, aggregation, and the verdict each have their own file so that hands working on them at the same time do not change the same file, which would stop at integration with a conflict. `scripts/` already holds `verify` and `integrate`, so the simulation script has its own folder. The dashboard is static files because the browser draws the graphs from the API.
- **Alternatives:** The stack's example as it is, with `models.py` and one `service.py` for all domain logic.

### 2026-12-03 The database is used through `sqlite3`, without SQLAlchemy
- **Decision:** The server reads and writes SQLite with the standard library's `sqlite3` module. SQLAlchemy is not a dependency.
- **Reason:** The project has one table and runs on a small machine. The spec already gives the storage as SQL, and aggregation is done in SQL, so the SQL of the spec becomes the code. One compiled dependency fewer has to exist for ARMv6.
- **Alternatives:** SQLAlchemy 2, as the stack's example rules assume. It gives model declarations and a migration tool, which one table does not need yet.
- **Verified:** On 2026-12-03 on the Mac (arm64, Python 3.11, warm caches), creating a FastAPI 0.165.0 app peaked at 51 MB and took 170 ms with `sqlite3` imported, and 76 MB and 400 ms with SQLAlchemy 2.1.9 and its ORM imported. Not measured on the Pi.

### 2026-12-03 `scripts/verify` installs uv when it is missing
- **Decision:** `scripts/verify` installs uv itself when the machine does not have it, with pipx. The workflow file stays at checking out the code and running `scripts/verify`.
- **Reason:** GitHub's hosted runner has no uv, and the first command of `scripts/verify` needs it. With the installation inside the script, the runner and a local run differ less, and the workflow file does not depend on the host.
- **Alternatives:** A step in the workflow file that installs uv.
- **Verified:** Read on 2026-12-03: the installed-software list of the Ubuntu 26.04 runner image (20261122.9.1), which `ubuntu-latest` points to, has no uv and has pipx 1.17.10. On 2026-12-05 the first run on `develop` (image 20261129.15.1) installed uv 0.13.12 with pipx and passed.

### 2026-12-03 The record of the experiment lives in `report/`, outside git
- **Decision:** What the first run of the head and hand roles shows is written to `report/`, a folder git ignores. Do not track it, and do not remove its line from `.gitignore`. Nothing about the experiment goes into the template repository.
- **Reason:** The template repository is for every project, and this record is about one. A tracked file would change only through the integration command, adding merges to the history of `develop` that the experiment observes. An ignored folder does not appear in worktrees, so which tools play which role stays outside the repository, as `docs/roles.md` says.
- **Alternatives:** The `orchestration/` folder of the template repository; a document outside both repositories; a tracked file in this repository.
- **Verified:** On 2026-12-03 with git 2.54.0, a worktree of a repository that ignores `report/` did not contain it, and the folder was still there after the worktree was removed. `scripts/integrate` removes only its own temporary folder.

### 2026-12-03 The repository keeps the default hash, SHA-1
- **Decision:** The repository uses Git's default object format, SHA-1, not SHA-256.
- **Reason:** SHA-256 repositories are a public preview on GitHub, and whether the automatic verification and the agents' tools work with them is unknown. The project is already a first run of the head and hand roles, and one more unknown would make a failure hard to place. The gain is small for a personal repository.
- **Alternatives:** SHA-256, chosen when the repository is created. It cannot be changed afterwards.
- **Verified:** On 2026-12-03 with git 2.54.0, the scenario tests of `scripts/integrate` passed 109 of 109 on SHA-256 repositories (`GIT_DEFAULT_HASH=sha256`). GitHub's "About repositories" page calls SHA-256 repositories a public preview and does not say whether Actions or rulesets support them.

### 2026-12-03 The server is reachable only inside the home network
- **Decision:** The server is used only inside the home network and is not opened to the internet. One fixed token and plain HTTP are enough.
- **Reason:** The devices send from inside the home, and the dashboard is read there. A server that cannot be reached from outside cannot be probed, so publishing the source does not expose it.
- **Alternatives:** Access from outside the home, which would need HTTPS and stronger authentication.

### 2026-12-03 The remote is a public GitHub repository
- **Decision:** The remote repository is on GitHub and is public.
- **Reason:** Nothing in the project is secret. On a public repository the protection of `main` is enforced on any plan, and the automatic verification runs on GitHub's hosted runners. `gh` is already logged in on the development machine, so an agent can read the result of the verification with it.
- **Alternatives:** A private repository. GitHub enforces rulesets and branch protection on a private repository only on a paid plan, and the plan of the account could not be read.
- **Verified:** On 2026-12-03, `gh` 2.106.0 was logged in to github.com with the `repo` and `workflow` scopes. The plan requirement for private repositories comes from GitHub's documentation as recorded in the template on 2026-11-30; it was not tried on the host.

### 2026-12-03 The ventilation verdict is per device and starts at "not needed"
- **Decision:** Each device has its own verdict. A device with no verdict yet starts at "not needed".
- **Reason:** One device is one room, so one room's value must not move another room's verdict. Until a device has reached 1000 ppm, nothing says its room needs ventilation. Hysteresis needs a previous verdict, and a first reading between 801 and 999 ppm has none.

### 2026-12-03 Thresholds of the ventilation verdict
- **Decision:** Ventilation is needed from 1000 ppm, and stops being needed at 800 ppm or less. Between the two, the previous verdict stays. The verdict has two levels only.
- **Reason:** 1000 ppm is where the references meet: the Korean standard for public-use facilities, and the guide values of the German Environment Agency (below 1000 ppm safe, 1000 to 2000 ppm improve ventilation). The 200 ppm gap is wider than the accuracy of the SCD41 near 1000 ppm (±75 ppm), so sensor error alone cannot flip the verdict, and the verdict clears only after the room has really been aired.
- **Alternatives:** A third level above 2000 ppm.
- **Verified:** Read on 2026-12-03: Sensirion SCD4x datasheet 1.5, Table 1 (accuracy); Umweltbundesamt hygienic guide values (2022); the Chungnam provincial page on indoor air quality for the Korean figure. The text of the enforcement rule itself was not checked.

### 2026-12-03 Development happens on the Mac
- **Decision:** Develop and experiment on the Mac. The Raspberry Pi 1 is needed only to deploy the finished server. No development tools go on the Pi.
- **Reason:** The Pi 1 is slow and has little memory, so it cannot carry development tools.

### 2026-12-03 The runtime premise belongs in the stack document
- **Decision:** The premise that the server runs on a Raspberry Pi 1 is written in the stack document (Tech Stack and General Rules), not in a feature spec.
- **Reason:** It constrains every feature, not one.

### 2026-12-03 The ventilation verdict uses CO2 only, with hysteresis
- **Decision:** Whether a room needs ventilation is judged from CO2 alone, with hysteresis.
- **Reason:** Ventilation is what changes CO2; temperature and humidity follow the weather and the heating or cooling. Hysteresis keeps the verdict from flipping back and forth near a threshold.

### 2026-12-03 A simulation script stands in for the sensor
- **Decision:** Until the sensor is built, a simulation script sends readings in its place.
- **Reason:** The server and the dashboard can be built and tested without waiting for the sensor.

### 2026-12-03 Data flow
- **Decision:** An ESP32 with an SCD41 sends readings over Wi-Fi as HTTP POST with a JSON body. A FastAPI server stores them in SQLite and serves the dashboard.
- **Reason:** FastAPI is a stack the template has ready. SQLite runs without a separate server process, which fits the memory of the Pi 1. HTTP POST needs no extra component such as a broker.

### 2026-12-03 Responses of `POST /api/readings`
- **Decision:** `201` with the stored Reading, `measured_at` always filled in. `401` when the token is missing or wrong, without telling the two apart. `422` with FastAPI's default validation error when the body breaks the format or the allowed values.
- **Reason:** The simulation script and the tests read the time the server assigned from the response; the device needs only the status code. One answer for every token failure keeps the device's handling single and tells an outsider nothing. FastAPI's error body already names the field and the reason.
- **Alternatives:** Separate answers for a missing and a wrong token; an error body of our own for `422`.

### 2026-12-03 Validation follows what the sensor can report
- **Decision:** Validation rejects only values the SCD41 cannot report: `co2_ppm` 0 to 40000, `temperature_c` -45 to 130, `humidity_percent` 0 to 100. A value outside the range in which the sensor's accuracy is specified (400 to 5000 ppm, -10 to 60 °C) is stored as it is. Judging a value inaccurate is the application's job where it uses the reading, not validation's. The bounds of the other fields are in `docs/features/Readings.md`.
- **Reason:** One rule for all three values. A value that may be imprecise is still a real measurement, and discarding it at the door would hide it from the application that has to judge it.
- **Alternatives:** The accuracy range as the bounds (-10 to 60 °C, and 400 ppm as the lower bound of CO2).
- **Verified:** Sensirion SCD4x datasheet, version 1.5 (July 2023), read on 2026-12-03: Tables 1 to 3 for the output and accuracy ranges, section 3.5.2 for the formulas that give -45 to 130 °C and 0 to 100 %RH.

### 2026-12-03 Format of a reading
- **Decision:** A device sends a reading as `POST /api/readings` with `Authorization: Bearer <token>`. Field names carry their unit: `co2_ppm`, `temperature_c`, `humidity_percent`, `rssi_dbm`, `uptime_s`. `rssi_dbm` and `uptime_s` are optional. Time is `measured_at` in unix seconds: the server's receive time, unless the device sends one. The three measured values are never null.
- **Reason:** Names with units are easier to read, and a hand implements from the spec alone. `/api` separates the API from the dashboard pages the same server serves. `rssi_dbm` and `uptime_s` tell a weak signal from a reboot when readings stop. An ESP32 has no clock that survives power-off, so it must be able to send without a time; the simulation script must be able to send past times. Unix seconds have no time zone, and grouping by time in SQL becomes integer division. The SCD41 reports its three values together, so a missing one never has to be stored.
- **Alternatives:** Short names (`co2`, `temp`, `rh`) with the units in the glossary; time assigned by the server only; `measured_at` as an ISO 8601 string; nullable measured values; `/readings` without the prefix.

### 2026-12-03 Two feature specs: Readings and Dashboard
- **Decision:** `docs/features/Readings.md` uses the server template and holds receiving, storage, the ventilation verdict, aggregation, and the query endpoints. `docs/features/Dashboard.md` uses the app template and holds only the page and its graphs; it refers to the query API of Readings. Both feature templates stay in `docs/templates/`.
- **Reason:** The server template has no place for screens and interactions. Head tasks run per spec, so the dashboard gets its own `plan` and `wrap`, and its `(human)` visual checks do not hold up the wrap of Readings. The dashboard depends on the API of Readings, not on its implementation.
- **Alternatives:** One spec for both.
