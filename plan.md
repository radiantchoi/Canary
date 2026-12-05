# Dashboard logic implementation plan

## 1. Goal & Context
- Goal and scope: implement the browser's pure status, time, range and graph-data functions.
- Branch: `feature/dashboard-logic`
- Owned files: `app/features/dashboard/static/logic.js` and `tests/dashboard/logic.test.js`. Page rendering, HTTP and vendor assets belong to other units.
- References: `docs/features/Dashboard.md`, `docs/features/Readings.md`, `docs/decisions.md`.

## 2. Technical Decisions
- Architecture: export pure JavaScript module functions. Pass the current time as an argument in Unix seconds. Use browser-local calendar fields for date labels.
- Libraries: None. Use the built-in Node test runner.
- Data model: consume device flags and API Point fields. Return aligned arrays in time, CO2, temperature and humidity order.

## 3. Todo List
For each TEST, run the focused Node test and confirm the expected failure before its IMPL step.
- [ ] T1.1 TEST: For (stale, ventilation_needed) of (true,true) and (true,false), expect 데이터 끊김. For (false,true) expect 환기 필요 and for (false,false) expect 환기 불필요.
- [ ] T1.2 IMPL: Return the status text from the flags.
- [ ] T2.1 TEST: Use a measured time constructed as local Jan 2, 2026 at 03:04. For elapsed seconds 0, 59, 60, 3599, 3600, 86399 and 86400 expect 방금, 방금, 1분 전, 59분 전, 1시간 전, 23시간 전 and 1월 2일 03:04 respectively.
- [ ] T2.2 IMPL: Format elapsed time and older local date labels.
- [ ] T3.1 TEST: At Unix second 3000001, select 24시간, 7일 and 30일. Expect to=3000001 in each case and (from,bucket_s) of (2913601,300), (2395201,1800) and (408001,7200).
- [ ] T3.2 IMPL: Build request parameters for each range.
- [ ] T4.1 TEST: For [65,250) and bucket_s=60, give Points at 60 and 180 with average triples (812.4,23.4,41.2) and (0,-1.5,0). Expect starts [60,120,180,240] and series [812.4,null,0,null], [23.4,null,-1.5,null], [41.2,null,0,null]. For [60,180) with no Points expect starts [60,120] and three [null,null] series.
- [ ] T4.2 IMPL: Emit every epoch-aligned bucket intersecting the half-open range, preserving Unix seconds and average precision.

## 4. Definition of Done
- [ ] The four computations pass `node --test tests/dashboard/logic.test.js`.
- [ ] `scripts/verify` passes.

## 5. Blocked
