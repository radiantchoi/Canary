# Dashboard uPlot implementation plan

## 1. Goal & Context
- Goal and scope: supply the three pinned uPlot files for offline graph rendering.
- Branch: `feature/dashboard-uplot`
- Owned files: the three files under `app/features/dashboard/static/vendor/`. The page and static routes belong to a later unit.
- References: `docs/features/Dashboard.md` (Drawing the Graphs), `docs/decisions.md`.

## 2. Technical Decisions
- Architecture: serve vendored files from the application in the page unit.
- Libraries: uPlot 1.6.32 from the published npm package, vendored directly.
- Data model: unchanged.

## 3. Todo List
- [x] T1.1 CHANGE: Extract dist/uPlot.iife.min.js, dist/uPlot.min.css and LICENSE from the uplot@1.6.32 npm tarball into the vendor directory under their original basenames. Keep the library addition in its own commit.
- [x] T1.2 VERIFY: Compare each destination byte-for-byte against its corresponding tarball member. All three comparisons must match.

## 4. Definition of Done
- [x] The pinned script, stylesheet and license are present and verified.
- [x] `scripts/verify` passes.

## 5. Blocked
