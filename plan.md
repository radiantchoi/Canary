# Dashboard Spec Implementation Plan

## 1. Goal & Context
- **Goal:** Complete `docs/features/Dashboard.md` so that its units of work can be planned.
- **Branch:** feature/dashboard-spec
- **Scope:** `docs/features/Dashboard.md`, the decisions behind it in `docs/decisions.md`, and what they change in `docs/stack/stack.md` and `scripts/verify`. Each part is written after the human agrees to it.
- **Out of Scope:** The application's code, the Units of Work list, and `docs/features/Readings.md`.
- **References:**
  - Spec: `docs/features/Dashboard.md`
  - The query API in `docs/features/Readings.md`
  - `docs/decisions.md`

## 2. Technical Decisions
- **Architecture:** No change.
- **Libraries:** None
- **Data Model:** No change.

## 3. Todo List

### T1: The page
- [x] **T1.1 CHANGE:** Write the overview, the data the page uses, its structure, its interaction flow, and what is out of scope, and record the decision.
- [x] **T1.2 VERIFY:** `scripts/verify` passes.

### T2: How the graphs are drawn
- [x] **T2.1 CHANGE:** Write how the page draws its graphs and how its logic is checked, once agreed, and record the decision.
- [x] **T2.2 VERIFY:** `scripts/verify` passes.

## 4. Definition of Done
- [x] `docs/features/Dashboard.md` has no placeholder left except the Units of Work list
- [x] The verify command passes

## 5. Blocked
