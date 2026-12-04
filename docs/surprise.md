# Surprises
Entries only. See `docs/records.md` for when to add, move, or delete an entry and its format.

## Open Entries

### 2026-12-05 The test helper of the averages takes the three values as one tuple
- **Type:** Pattern deviation
- **Context:** `tests/readings/test_aggregation.py` (`feature/readings-aggregation`, Head-Note)
- **Details:** `plan.md` gave the helper as `store(connection, device, measured_at, co2_ppm, temperature_c, humidity_percent)`. Six parameters exceed Ruff's max-args of 5 (`PLR0913`), so the hand wrote `store(connection, device, measured_at, (co2_ppm, temperature_c, humidity_percent))`. The tests are otherwise as planned. A plan that names a function with more than five parameters cannot be followed as written.
- **Pending:** Whether the human accepts the helper as it is.
- **Options:** (a) Accept it as it is and delete this entry (recommended: it is test code, reads clearly, and keeps the lint rule). (b) Store rows in the test through `insert_reading` of `repository.py`, like `tests/readings/test_repository.py`, now that both are on `develop`; this ties the tests of aggregation to the repository, which the plan avoided on purpose.
- **Revisit:** At the next `plan` of Readings.

### 2026-12-05 The simulation script has not run against the real server
- **Type:** Check not yet possible
- **Context:** `tools/simulate.py` (`feature/readings-simulation`, Head-Note)
- **Details:** `develop` has no `POST /api/readings` yet, so the hand checked `backfill` and `live` only against a stand-in server that answers `201`. Against the real app the script stops on its `404`.
- **Pending:** Run `backfill` and `live` against the real server and confirm the readings are stored.
- **Revisit:** When the unit of the three endpoints is integrated.
