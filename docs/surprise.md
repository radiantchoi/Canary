# Surprises
Entries only. See `docs/records.md` for when to add, move, or delete an entry and its format.

## Open Entries

### 2026-12-05 The simulation script has not run against the real server
- **Type:** Check not yet possible
- **Context:** `tools/simulate.py` (`feature/readings-simulation`, Head-Note)
- **Details:** `develop` has no `POST /api/readings` yet, so the hand checked `backfill` and `live` only against a stand-in server that answers `201`. Against the real app the script stops on its `404`.
- **Pending:** Run `backfill` and `live` against the real server and confirm the readings are stored.
- **Revisit:** When the unit of the three endpoints is integrated.
