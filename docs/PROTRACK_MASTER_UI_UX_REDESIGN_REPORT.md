# ProTrack master UI/UX redesign

Overall status: **PARTIAL**

Branch: `rca/shared-regression-recovery`  
HEAD: `42d2d6af8ac23536b0e9f9dff2787c047a849436`  
No commit, push, merge, or deploy.

Detailed reports:

- `docs/PROTRACK_PROJECTS_UI_REDESIGN_REPORT.md` — PARTIAL
- `docs/PROTRACK_SALES_CUSTOMER_DIRECTORY_REDESIGN_REPORT.md` — PARTIAL
- `docs/PROTRACK_FINANCE_NAVIGATION_CONSOLIDATION_REPORT.md` — navigation PASS

## Discovery

HEAD had moved from `5fe739c` to `42d2d6a` before this pass. That commit already contains the customer directory. The working tree also had unrelated uncommitted work: the restored finance regression test, the HTTP 409 handler, finance label files, opportunity files, and generated files. Those were left as they were.

## Design

Shared tokens now use a pearl background (`#F7F8FC`), white surfaces, navy text (`#182B49`), border `#DCE5F1`, and primary blue `#2878E5`. The sidebar stays deep navy so the shell stays readable. This is a token update, not a screen-by-screen restyle of every module.

## Navigation

Projects opens the planning board inside the main sidebar. Sales remains Customers only. Finance contains Analytics and Predictive Intelligence.

## Projects

Cards drop the part description and place Designer and Surfacer on the right. Teams with zero active projects are hidden in the page. The wall API still returns empty placeholders. The wall-monitor route is light, and that role still uses its own layout.

## Sales

Existing customer directory, documented above. Not rebuilt in this pass.

## Finance

Navigation only. No calculation changes.

## Tests and browser

Frontend `tsc -b` and `npm run build` completed with exit 0. The production build still prints the existing MUI `isFirefox` / `isJSDOM` warnings.

On a temporary SQLite file: 19 passed in `tests/test_planning_board.py` and `tests/test_sales_customer_directory.py`.

Isolated API `127.0.0.1:8093` and Vite `127.0.0.1:5176`, disposable database, not `protrack.db`. Both processes were stopped afterward.

Checked in the browser:

- `/projects` keeps the sidebar and shows the light board.
- Sales Customers lists Prosohm Mills.
- Finance expands to Analytics and Predictive Intelligence.
- `/analytics` and `/predictive` open.
- Predictive Intelligence at 390px width.

Screenshots: `projects-board-pearl.png`, `sales-customers-pearl.png`, `predictive-phone.png`.

## Remaining gaps

- The disposable database had no projects, so a filled planning card and Late / Coming Up rows were not on screen.
- The Planning Board role still does not get the full module sidebar.
- Sales column drag-reorder, owner search, and the customer-since range control are still open.
- Pearl styling is applied through shared tokens. Individual modules were not all redrawn.

## Recommended next steps

Seed one active project in a disposable database and review a real card, including a team that should disappear and return. Then add the remaining Sales directory controls. Do not commit until that review.
