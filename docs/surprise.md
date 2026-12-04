# Surprises
Entries only. See `docs/records.md` for when to add, move, or delete an entry and its format.

## Open Entries

### 2026-12-05 The startup runs blocking `sqlite3` calls inside `async def`
- **Type:** Pattern deviation
- **Context:** `app/main.py`, the lifespan (`feature/readings-core`, Head-Note); General Rule 3 of `docs/stack/stack.md`
- **Details:** Starlette requires the lifespan to be async, so it calls `connect` and `create_schema` directly inside `async def`. General Rule 3 says never to call blocking I/O inside `async def`. The code comments that this is harmless because no request is served before startup ends.
- **Pending:** Whether to accept this as an exception and note it in General Rule 3.
- **Options:** Note in General Rule 3 that the lifespan may block, since it runs before any request (recommended: it is short, runs once, and keeps the code plain); or run the setup with `run_in_threadpool`, which adds code for no gain at startup.
- **Revisit:** Before the next round of Readings is planned.

### 2026-12-05 The simulation script has not run against the real server
- **Type:** Check not yet possible
- **Context:** `tools/simulate.py` (`feature/readings-simulation`, Head-Note)
- **Details:** `develop` has no `POST /api/readings` yet, so the hand checked `backfill` and `live` only against a stand-in server that answers `201`. Against the real app the script stops on its `404`.
- **Pending:** Run `backfill` and `live` against the real server and confirm the readings are stored.
- **Revisit:** When the unit of the three endpoints is integrated.
