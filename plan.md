# Memory Wording in the Decisions Implementation Plan

## 1. Goal & Context
- **Goal:** The two decision entries that name 256 MB no longer carry that figure, which was an assumption and turned out wrong.
- **Branch:** feature/decisions-memory-wording *(one unit of work, created from `develop`)*
- **Scope:** One sentence in each of two entries of `docs/decisions.md`, with the wording the human agreed to on 2026-12-07.
- **Out of Scope:** The decisions themselves, which do not change. A record of the measured memory or of the first boot on the Pi; that belongs to the deployment documents.
- **References:**
  - `docs/decisions.md`: "2026-12-03 Python 3.13" and "2026-12-03 The database is used through `sqlite3`, without SQLAlchemy"
  - `docs/stack/stack.md`: the Runtime target now says 512 MB

## 2. Technical Decisions
- **Architecture:** None.
- **Libraries:** None.
- **Data Model:** None.

## 3. Todo List

### T1: Exempt work: remove the wrong figure
- [ ] **T1.1 CHANGE:** In the `sqlite3` entry, the Reason says "The project has one table and runs on a small machine." instead of "The project has one table and a 256 MB machine."
- [ ] **T1.2 CHANGE:** In the Python 3.13 entry, Verified says "Whether that OS runs well on the Pi was not checked." instead of "Whether that OS runs well in 256 MB was not checked."
- [ ] **T1.3 VERIFY:** `scripts/verify` passes.

## 4. Definition of Done
- [ ] `docs/decisions.md` does not mention 256 MB
- [ ] The verify command passes

## 5. Blocked
