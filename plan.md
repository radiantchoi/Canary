# Pi Memory in the Stack Document Implementation Plan

## 1. Goal & Context
- **Goal:** The stack document states the measured memory of the Raspberry Pi 1 instead of the 256 MB assumption.
- **Branch:** feature/pi-memory-docs *(one unit of work, created from `develop`)*
- **Scope:** The Runtime target line of `docs/stack/stack.md`.
- **Out of Scope:** The dated entries of `docs/decisions.md` that mention 256 MB, deployment documents, and any code.
- **References:**
  - `docs/stack/stack.md`
  - Measurement: on 2026-12-07 on the Pi 1 Model B, running Raspberry Pi OS Lite 32-bit of 2026-12-05, `free -m` showed 426 MB in total. The human read it at the console. A 256 MB board cannot show that total.

## 2. Technical Decisions
- **Architecture:** None.
- **Libraries:** None.
- **Data Model:** None.

## 3. Todo List

### T1: Exempt work: state the measured memory
- [ ] **T1.1 CHANGE:** In `docs/stack/stack.md`, the Runtime target says the Pi has 512 MB of memory, not that it is assumed to have 256 MB.
- [ ] **T1.2 VERIFY:** `scripts/verify` passes.

## 4. Definition of Done
- [ ] `docs/stack/stack.md` gives the Pi's memory as 512 MB
- [ ] The verify command passes

## 5. Blocked
