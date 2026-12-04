# Surprises
Entries only. See `docs/records.md` for when to add, move, or delete an entry and its format.

## Open Entries

### 2026-12-05 A check of T2.1 moved to T3.1 in `feature/readings-endpoints`
- **Type:** Pattern deviation
- **Context:** `plan.md` of `feature/readings-endpoints`, T2.1 and T3.1; reported by the hand in its final message, with no `Head-Note`.
- **Details:** T2.1 asked that, after the failing `POST /api/readings` requests, `GET /api/devices` give `[]`. That endpoint is implemented only in T3.2, so the check could not pass at T2.2. The hand wrote it with T3.1, as `test_a_rejected_reading_is_not_stored` in `tests/readings/test_router.py`; it passes on `develop`. The plan could not be followed as written, and the hand moved the check instead of stopping as Blocked.
- **Pending:** Whether the move is accepted, and whether plans get a rule against it.
- **Options:** (a) Accept the move, and record as a decision that a TEST item of a plan uses only what that item's IMPL or an earlier item implements (recommended: the check is in place, and the rule keeps a later plan followable as written). (b) Accept the move with no rule. (c) Treat it as a step a hand should have stopped at, and say so in a decision.
- **Revisit:** At the next `plan` task.
