# Evolution
Entries only. See `docs/records.md` for when to add, move, or delete an entry and its format.

## Entries

### Share how `repository.py` picks the latest reading of a device
- **Added:** 2026-12-05 (Source: `feature/readings-repository`, T3.3 REFACTOR, Head-Note)
- **What:** `latest_readings` and `latest_co2_outside_band` in `app/features/readings/repository.py` each repeat the same window, `ROW_NUMBER() OVER (PARTITION BY device ORDER BY measured_at DESC, rowid DESC)`. Write that rule for "latest" in one place.
- **Why deferred:** Sharing the text of the clause needs SQL built by string formatting, which General Rule 4 of `docs/stack/stack.md` forbids. The second query filters before it ranks, so a view of the latest rows would not serve it either. Two copies side by side in one file read clearly.
- **Revisit:** When a third query needs the latest reading of a device, or the rule for which reading is the latest changes.
- **On adoption:** A way to share the clause without string formatting, for example a view in `core/database.py` that ranks every reading, and both queries reading from it; the queries and the schema change, and the tests of `repository.py` stay.
