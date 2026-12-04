# Readings Verdict Implementation Plan

## 1. Goal & Context
- **Goal:** Judge a device's state from plain values: whether ventilation is needed, whether the device is stale, and which values are outside the accuracy range.
- **Branch:** `feature/readings-verdict`
- **Scope:** `app/features/__init__.py`, `app/features/readings/__init__.py`, `app/features/readings/verdict.py`, `tests/readings/__init__.py`, `tests/readings/test_verdict.py`.
- **Out of Scope:** SQL, including the query that finds the CO2 a verdict follows from (a later round, in `repository.py`). Schemas. Any HTTP code.
- **References:**
  - Spec: `docs/features/Readings.md` (Ventilation Verdict, Accuracy Range, List the Devices)
  - `docs/decisions.md`: "Thresholds of the ventilation verdict", "The ventilation verdict is per device and starts at \"not needed\"", "A device whose readings stopped is marked stale", "The server names the values outside the accuracy range"

## 2. Technical Decisions
- **Architecture:** Pure functions on plain values. The module imports nothing from the project, so the query and the service of later rounds can use it without depending on schemas.
- **Libraries:** None.
- **Data Model:** None.
- **Interfaces** (later rounds use these names):
  - Constants: `VENTILATION_NEEDED_FROM_PPM = 1000`, `VENTILATION_NOT_NEEDED_UP_TO_PPM = 800`, `STALE_AFTER_S = 600`.
  - `ventilation_needed(latest_co2_outside_band_ppm: int | None) -> bool`. The argument is the `co2_ppm` of the device's latest reading that is not between 801 and 999, or `None` when the device has no such reading. The spec states that the verdict after all readings is "needed" exactly when this value is 1000 or more. A value from 801 to 999 is a caller's mistake and raises `ValueError`.
  - `is_stale(measured_at: int, now: int) -> bool`: true when `now - measured_at > STALE_AFTER_S`.
  - `outside_accuracy_range(co2_ppm: int, temperature_c: float) -> list[str]`: the names of the values outside their range (`co2_ppm` 400 to 5000, `temperature_c` -10 to 60, both ends inside), in the order `co2_ppm`, `temperature_c`. The ranges are constants in this module.
- **Package files** (`feature/readings-schemas` creates the same files with the same content, so they merge cleanly; copy each line exactly):
  - `app/features/__init__.py`: `"""Features of the Canary server."""`
  - `app/features/readings/__init__.py`: `"""Readings: receiving, storing, and judging readings."""`
  - `tests/readings/__init__.py`: `"""Tests of the readings feature."""`

## 3. Todo List

### T1: Ventilation verdict
- [x] **T1.1 TEST:** In `tests/readings/test_verdict.py`:
  - `ventilation_needed(None)` is `False`.
  - `ventilation_needed(1000)` and `ventilation_needed(40000)` are `True`.
  - `ventilation_needed(800)` and `ventilation_needed(0)` are `False`.
  - `ventilation_needed(801)`, `ventilation_needed(900)`, and `ventilation_needed(999)` raise `ValueError`.
  - The rule followed reading by reading agrees: for each sequence below, the test computes the argument as the last value not between 801 and 999 (or `None`), and `ventilation_needed` of it equals the expected verdict.
    - `[]` → `False`
    - `[900]` → `False` (no verdict yet, starts at "not needed")
    - `[1000]` → `True`
    - `[1000, 900]` → `True` (stays)
    - `[1000, 900, 801]` → `True`
    - `[1000, 900, 800]` → `False`
    - `[1200, 750, 999]` → `False`
    - `[600, 1000, 850, 999, 801]` → `True`
- [x] **T1.2 IMPL:** The constants and `ventilation_needed`.

### T2: Stale
- [x] **T2.1 TEST:** With `now = 1796275200`:
  - `is_stale(1796275200, now)` is `False`.
  - `is_stale(1796274600, now)` (600 seconds before) is `False`.
  - `is_stale(1796274599, now)` (601 seconds before) is `True`.
  - `is_stale(1796275500, now)` (300 seconds ahead) is `False`.
- [x] **T2.2 IMPL:** `STALE_AFTER_S` and `is_stale`.

### T3: Accuracy range
- [ ] **T3.1 TEST:**
  - `outside_accuracy_range(400, -10)`, `(5000, 60)`, and `(812, 23.4)` give `[]`.
  - `(399, 20.0)` and `(5001, 20.0)` give `["co2_ppm"]`.
  - `(800, -10.1)` and `(800, 60.1)` give `["temperature_c"]`.
  - `(380, 65.0)` gives `["co2_ppm", "temperature_c"]`.
- [ ] **T3.2 IMPL:** `outside_accuracy_range` and its range constants.

## 4. Definition of Done
- [ ] Given plain values, the module gives the verdict, `stale`, and `outside_accuracy_range` as the spec defines them.
- [ ] The verify command passes

## 5. Blocked
Leave this section empty when writing the plan. An implementer that stops instead of guessing adds an entry in the form below. Whoever resolves the entry deletes it.
```markdown
- **Stopped at:** [Task item, e.g. T1.2]
- **Reason:** [What is unclear, missing, or failing; for a failed command, the command and its output]
- **Needs:** [The answer or change that would let the work continue]
```
