# Orchestration Folder Without Trial Records Implementation Plan

## 1. Goal & Context
- **Goal:** Bring `orchestration/README.md` and `orchestration/paseo.md` to the template's version of 2026-12-07 (`b0b2b5b`), which holds no trial records.
- **Branch:** `feature/orchestration-drop-trials`
- **Scope:** The two files of `orchestration/`, each replaced as a whole.
- **Out of Scope:** Every other file. The trial records that the old files held: they move to `report/experiment.md`, which git ignores (`docs/decisions.md`, 2026-12-03), so they are not part of this branch.
- **References:**
  - The template repository's `main` at `b0b2b5b`

## 2. Technical Decisions
- **Architecture:** No change.
- **Libraries:** None.
- **Data Model:** None.

## 3. Todo List

### T1: The orchestration folder
- [ ] **T1.1 CHANGE:** Replace `orchestration/README.md` and `orchestration/paseo.md` with the template's files, unchanged.
- [ ] **T1.2 VERIFY:** `scripts/verify` passes.

## 4. Definition of Done
- [ ] The two files are the same as the template's.
- [ ] The verify command passes

## 5. Blocked
Leave this section empty when writing the plan. An implementer that stops instead of guessing adds an entry in the form below. Whoever resolves the entry deletes it.
```markdown
- **Stopped at:** [Task item, e.g. T1.2]
- **Reason:** [What is unclear, missing, or failing; for a failed command, the command and its output]
- **Needs:** [The answer or change that would let the work continue]
```
