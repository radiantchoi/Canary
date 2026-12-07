# Feature Spec: Dashboard

## Overview
One page that shows, for each device, whether the room needs ventilation now, and graphs of one device's readings over time.

## Data and Models

### Entities
The page reads everything from the query API in `docs/features/Readings.md`, and uses none of its code:
- **Device item:** one item of `GET /api/devices`: `device`, `ventilation_needed`, `stale`, `outside_accuracy_range`, and `latest`.
- **Point:** one item of `points` from `GET /api/devices/{device}/averages`.

### Local Types
**Range:** the time a graph covers, with the bucket the page asks for.

| Range | Label | `to - from` | `bucket_s` | Buckets |
|---|---|---|---|---|
| 24 hours | `24시간` | 86400 | 300 | 288 |
| 7 days | `7일` | 604800 | 1800 | 336 |
| 30 days | `30일` | 2592000 | 7200 | 360 |

`to` is the browser's time in unix seconds when the page asks, and `from` is `to` minus the range.

**Status:** what a card says about a device. Exactly one applies:

| Status | Text | When |
|---|---|---|
| Lost | `데이터 끊김` | `stale` is true |
| Needed | `환기 필요` | not stale, and `ventilation_needed` is true |
| Not needed | `환기 불필요` | not stale, and `ventilation_needed` is false |

## UI Structure
The text of the page is in Korean. The layout is one column, made for a phone; on a wide screen the same column is centered.

### 1. Dashboard
- The only page, served at `/`.
  - **Title:** `Canary`.
  - **Device cards:** one card for each Device item, in the order of the response.
    - The device name, and its Status in large text.
    - The latest values: `co2_ppm` as a whole number with `ppm`, `temperature_c` with one decimal and `°C`, `humidity_percent` as a whole number with `%`.
    - Next to a value whose field is in `outside_accuracy_range`: `부정확할 수 있음`.
    - When the latest reading was measured, from `measured_at` and the browser's time: `방금` under 1 minute, `N분 전` under 1 hour, `N시간 전` under 24 hours, and otherwise the date and time in the browser's time zone, as `M월 D일 HH:MM`.
    - `rssi_dbm` in small text, as `Wi-Fi -58 dBm`. Left out when the reading has none. `uptime_s` is not shown.
    - The card of the selected device is marked as selected.
  - **Graphs:** the selected device's name, three buttons to choose the Range, and three graphs, one below the other: CO2, temperature, and humidity.
    - Each graph draws the average of its value from the Points over time. The time axis is in the browser's time zone.
    - The CO2 graph has a horizontal line at 800 and one at 1000.
    - Where a bucket has no Point, the line is broken, not drawn across the gap.
  - **Messages:**
    - `아직 받은 읽기가 없습니다`: in place of the cards and the graphs, when the device list is empty.
    - `서버에 연결할 수 없습니다`: above the cards, while the last request to the API has failed.

### Drawing the Graphs
- The graphs are drawn with [uPlot](https://github.com/leeoniya/uPlot) 1.6.32.
- Its files are kept in the repository, in `app/features/dashboard/static/vendor/`, unchanged from the npm package: `dist/uPlot.iife.min.js`, `dist/uPlot.min.css`, and `LICENSE`. The page loads nothing from outside the server, because the home network may have no way out.
- uPlot takes the time of a point in unix seconds, so `start` is passed as it is. A bucket with no Point is passed as `null`, which breaks the line.

### Logic and Its Tests
- What the page computes is kept apart from what it shows. The computing is in `app/features/dashboard/static/logic.js`: functions that take values and return values, and touch neither the document nor the network. It holds at least: choosing the Status of a Device item, the text for when a reading was measured, `from`, `to`, and `bucket_s` for a Range, and turning Points into the arrays uPlot draws, with `null` for a bucket without a Point.
- The rest of the page's script reads the API, calls these functions, and changes the document. It is visual work, checked by eye.
- `logic.js` is a JavaScript module. The page loads it, and so do its tests, which are in `tests/dashboard/` in files named `*.test.js` and run with Node's built-in test runner. No npm package is used.

## Interaction Flow
- Opening the page
  - The page asks for the device list and shows the cards.
  - The first device is selected, with the Range of 24 hours, and the page asks for its averages and draws the graphs.
  - If the list is empty, the page shows the message for it and no graphs.
- Selecting a device
  - Pressing a card selects its device. The page asks for that device's averages with the current Range and draws the graphs again.
- Choosing a Range
  - Pressing a Range button asks for the selected device's averages with that Range and draws the graphs again.
- Refreshing
  - Every 60 seconds the page asks again for the device list, and for the averages of the selected device with the current Range. The selection and the Range stay.
- A failed request
  - The cards and graphs keep what they last showed, and the page shows the message for it.
  - The message goes away when a later request succeeds.

## Out of Scope
- Several devices in one graph.
- Changing the thresholds (800, 1000) or the Ranges on the page.
- Exporting data.
- Notifications.

## Units of Work
Whoever plans the work (the head, when roles are used) maintains this list. Number the units in the order to build them; After names the units that must be integrated first. Each unit is one feature branch with its own `plan.md`; leave Branch empty until the unit is planned. Where a unit stands is read from git (`scripts/integrate --status`), not written here.

| # | Unit | After | Branch |
|---|---|---|---|
| 1 | Status and time labels, range parameters, and graph data with gaps | none | `feature/dashboard-logic` |
| 2 | Local uPlot 1.6.32 script, stylesheet, and license | none | `feature/dashboard-uplot` |
| 3 | Serve the dashboard and connect cards, graphs, selection, refresh, and request feedback to the Readings API | 1, 2 | |
