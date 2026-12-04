# Readings Spec Implementation Plan

## 1. Goal & Context
- **Goal:** Complete `docs/features/Readings.md` so that its units of work can be planned.
- **Branch:** feature/readings-spec
- **Scope:** The sections of `docs/features/Readings.md` that are still placeholders, and the decisions behind them in `docs/decisions.md`. Each part is written after the human agrees to it.
- **Out of Scope:** Code, the Units of Work list, and `docs/features/Dashboard.md`.
- **References:**
  - Spec: `docs/features/Readings.md`
  - `docs/decisions.md`

## 2. Technical Decisions
- **Architecture:** No change.
- **Libraries:** None
- **Data Model:** No change.

## 3. Todo List

### T1: Query endpoints
- [x] **T1.1 CHANGE:** Add `GET /api/devices` and `GET /api/devices/{device}/averages` to the spec, and record the decision.
- [x] **T1.2 VERIFY:** `scripts/verify` passes.

### T2: Readings that are old or outside the accuracy range
- [x] **T2.1 CHANGE:** Write how the application treats a device whose readings stopped, and a value outside the sensor's accuracy range.
- [x] **T2.2 VERIFY:** `scripts/verify` passes.

### T3: Remaining sections
- [x] **T3.1 CHANGE:** Fill in Overview, Service Flow, and Out of Scope.
- [x] **T3.2 VERIFY:** `scripts/verify` passes.

## 4. Definition of Done
- [x] `docs/features/Readings.md` has no placeholder left except the Units of Work list
- [x] The verify command passes

## 5. Blocked
