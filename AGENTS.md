# AGENTS.md

The rules for this repository are in the documents imported below. Read all of them before any work; if your tool does not load `@` lines by itself, open each file.

@docs/workflow.md
@docs/roles.md
@docs/stack/stack.md

## Project
- Canary receives CO2, temperature, and humidity readings from ESP32 + SCD41 sensors at home, stores them, and shows when a room needs ventilation.
- **Philosophy:** Small and readable. It runs on a Raspberry Pi 1, and code that reads well comes before code that is clever.
- **Key features:** receiving and storing readings and judging ventilation (`docs/features/Readings.md`), and the dashboard (`docs/features/Dashboard.md`).
- **Out of scope:** access from outside the home network, HTTPS, and user accounts.
- **Target users:** the people living in the home.
- **Language:** Documents that agents read are in English and short. `README.md` is in Korean. Talk with the human in Korean.
- **Host:** GitHub, `radiantchoi/Canary`. Read the result of the automatic verification of `develop` with `gh run list --branch develop --workflow verify --limit 1 --json databaseId,status,conclusion,headSha`; the run of your integration is the one whose `headSha` is the merge commit on `develop`. While it is still running, `gh run watch <databaseId> --exit-status` waits for it. Wait up to 10 minutes.
