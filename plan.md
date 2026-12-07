# Head in the Main Checkout, From the Template Implementation Plan

## 1. Goal & Context
- **Goal:** Bring the roles' files to the template's version of 2026-12-07 (`0731483`), in which a head works in the main checkout and its start is refused when that checkout has changes.
- **Branch:** `feature/template-head-main-checkout`
- **Scope:** `docs/roles.md`, `orchestration/README.md`, `orchestration/paseo.md`, and `scripts/integrate`, each replaced as a whole. One entry in `docs/decisions.md` for what the human decided on 2026-12-07.
- **Out of Scope:** Every other file. The tests of `scripts/integrate`: they live in the template repository and ran there.
- **References:**
  - The template repository's `main` at `0731483` (its changes since `b0b2b5b`: `b34f3da`, `ecb6b6c`, `0731483`)

## 2. Technical Decisions
- **Architecture:** No change.
- **Libraries:** None.
- **Data Model:** None.

## 3. Todo List

### T1: The roles' files
- [x] **T1.1 CHANGE:** Replace `docs/roles.md`, `orchestration/README.md`, and `orchestration/paseo.md` with the template's files, unchanged.
- [x] **T1.2 CHANGE:** Replace `scripts/integrate` with the template's file, unchanged, keeping it executable.
- [x] **T1.3 CHANGE:** Add an entry to `docs/decisions.md`: a head works in the main checkout, and `report/` stays there.
- [ ] **T1.4 VERIFY:** `scripts/verify` passes.

## 4. Definition of Done
- [ ] The four files are the same as the template's.
- [ ] The verify command passes

## 5. Blocked
Leave this section empty when writing the plan. An implementer that stops instead of guessing adds an entry in the form below. Whoever resolves the entry deletes it.
```markdown
- **Stopped at:** [Task item, e.g. T1.2]
- **Reason:** [What is unclear, missing, or failing; for a failed command, the command and its output]
- **Needs:** [The answer or change that would let the work continue]
```
