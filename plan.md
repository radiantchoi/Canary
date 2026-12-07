# Roles Template of 2026-12-07 Implementation Plan

## 1. Goal & Context
- **Goal:** Bring the shared documents and the integration command to the template's version of 2026-12-07, in which one head lives for one round and Paseo starts the hands.
- **Branch:** `feature/roles-round-template`
- **Scope:** The files the template owns (`docs/workflow.md`, `docs/roles.md`, `docs/records.md`, `scripts/integrate`, `docs/templates/feature_app.md`, `docs/templates/feature_server.md`), the `orchestration/` folder, the `## Provisional` heading of `docs/decisions.md`, the Units of Work tables of the two feature specs, and the Project Structure of `docs/stack/stack.md`.
- **Out of Scope:** Any change to `app/`, `tests/`, or `tools/`. New entries in the record documents. The worktree kept for heads, which the human makes. Running a round with the new roles.
- **References:**
  - The template repository's `main` at `ed28a80`, and its README section "이미 셋업한 프로젝트에 반영하기"

## 2. Technical Decisions
- **Architecture:** No change to the application. `orchestration/` becomes a tracked top-level folder, so that a head reads `orchestration/paseo.md` in its worktree.
- **Libraries:** None.
- **Data Model:** None.

## 3. Todo List

### T1: Files the template owns
- [ ] **T1.1 CHANGE:** Replace `docs/workflow.md`, `docs/roles.md`, `docs/records.md`, `docs/templates/feature_app.md`, and `docs/templates/feature_server.md` with the template's files, unchanged.
- [ ] **T1.2 CHANGE:** Replace `scripts/integrate` with the template's file, unchanged and executable.

### T2: The orchestration folder
- [ ] **T2.1 CHANGE:** Track `orchestration/README.md` and `orchestration/paseo.md` as the template has them. `orchestration/launcher.md` is not kept.

### T3: Documents of this project
- [ ] **T3.1 CHANGE:** Add a `## Provisional` heading above `## Entries` in `docs/decisions.md`, with no entry.
- [ ] **T3.2 CHANGE:** Add `orchestration/` to the Project Structure of `docs/stack/stack.md`.
- [ ] **T3.3 CHANGE:** In `docs/features/Readings.md` and `docs/features/Dashboard.md`, give the Units of Work the template's sentence and the columns `#`, Unit, After, Branch. The human confirms the After values before this item is committed.

### T4: Verification
- [ ] **T4.1 VERIFY:** `scripts/verify` passes.

## 4. Definition of Done
- [ ] A head started with `Task: round docs/features/Dashboard.md` finds its rules, the Paseo calls, and the unit to plan in this repository.
- [ ] The verify command passes

## 5. Blocked
Leave this section empty when writing the plan. An implementer that stops instead of guessing adds an entry in the form below. Whoever resolves the entry deletes it.
```markdown
- **Stopped at:** [Task item, e.g. T1.2]
- **Reason:** [What is unclear, missing, or failing; for a failed command, the command and its output]
- **Needs:** [The answer or change that would let the work continue]
```
