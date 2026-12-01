# Stage 3 workforce consolidation implementation report

Date: 1 December 2026. Developer environment only. Production was not opened.

Status: **PARTIAL**

## 1. Executive summary

Workload, Resource Planning, and Calendar are now one Engineering Operations entry, **Workforce**. The existing pages, routes, APIs, and permission gates are unchanged. A compact header and view switcher sit on each page. `/workforce` opens Workload when that module is granted.

The admin session was checked in the browser at 1280×800 and 1440×900. A user who lacks one of the three modules was not signed in, and the Playwright spec was not executed.

## 2. Pre-implementation audit

`docs/STAGE_3_PRE_IMPLEMENTATION_AUDIT.md` was written before the code change. It records the three routes, the role modules, and the decision to keep the pages.

## 3. Current architecture

Each view remains its own route and page:

- `/workload` — `WorkloadPage`, gate `canViewWorkload`
- `/resource-planning` — `ResourcePlanningPage`, gate `canViewResourcePlanning`
- `/calendar` — `EngineeringCalendarPage`, gate module `calendar`

No scheduling service, workload query, or calendar query was edited.

## 4. Navigation changes

`NAV_MODULE_CONFIG` no longer emits Workload, Resource Planning, or Calendar. `getMainNavItems` inserts one **Workforce** item after Timesheets when the user has at least one of those grants. The Planning Board role still receives only Projects and Help Desk.

The item links to `/workforce`. It stays highlighted on `/workforce`, `/workload`, `/resource-planning`, and `/calendar`.

In the developer browser, Engineering Operations showed Dashboard, Projects, Timesheets, Workforce, Assistant. The three old labels were absent. Finance, HR, IT, Sales, and Administration were still present.

## 5. Unified workspace

Each page replaces its old title with `WorkforceWorkspaceHeader`: title **Workforce**, subtitle “Workload, assignments, and the project calendar”, and the same compact toggle style as the Projects switcher.

The top bar label for all three routes, and for `/workforce`, is Workforce. `/calendar` previously had no breadcrumb label and fell through to Dashboard.

## 6. Default view

Workload is the default. It is the team overview already on the page: designer counts, weekly hours, allocation heatmap, utilization, and the designer table. Resource Planning is the assignment workspace. Calendar is the project timeline.

`workforceDefaultPath` returns `/workload` when `canViewWorkload` is true, otherwise Resource Planning, otherwise Calendar, otherwise `/dashboard`. Admin `/workforce` landed on `/workload`.

## 7. Workload

The page body is the existing heatmap, KPI strip, team filter, and designer table. The filter drawer opened and showed Team / All Teams. No workload formula was edited. Search, sort, and pagination were not present before and were not added.

## 8. Resource Planning

The switch opened `/resource-planning`. The existing tabs were present: Capacity & projects, Shifts & people, Computers & software, Forecast, Skill match, Reports, Data quality. No assignment was saved. Shift Day/Week/Month was not clicked in this pass.

## 9. Calendar

The switch opened `/calendar`. The existing health chips and team timeline rendered, including tool 2649. No calendar calculation was edited.

## 10. View switcher

The toggle navigates to the existing route. Options the permission helpers deny are omitted. With fewer than two views the toggle is not rendered. Direct URLs still hit the existing route guards. The toggle buttons use accessible names “Workload view”, “Resource Planning view”, and “Calendar view” so they do not collide with the shift panel’s Calendar button.

## 11. Permissions

Module keys, specials, and route guards were not changed. The sidebar uses the same helpers, with an extra module check so the Planning Board role’s `canViewWorkload` override does not add Workforce to that role’s nav.

A Design Leader (workload and calendar, no resource planning) was not signed in, so the hidden Resource Planning toggle was not seen in the browser.

## 12. Data and calculation integrity

No API, service, model, assignment, timesheet, or project calculation was changed. No migration. No project or employee row was edited. The monthly forecast bar on Workload is the existing on-page estimate.

## 13. Files changed

- `frontend/src/utils/permissions.ts`
- `frontend/src/components/layout/AppSidebar.tsx`
- `frontend/src/components/layout/AppBreadcrumbs.tsx`
- `frontend/src/components/workforce/WorkforceViewSwitch.tsx`
- `frontend/src/components/workforce/WorkforceWorkspaceHeader.tsx`
- `frontend/src/routes/WorkforceHomeRedirect.tsx`
- `frontend/src/App.tsx`
- `frontend/src/pages/WorkloadPage.tsx`
- `frontend/src/pages/ResourcePlanningPage.tsx`
- `frontend/src/pages/EngineeringCalendarPage.tsx`
- `frontend/e2e/resource-planning.spec.ts` (heading expectation only)
- `docs/STAGE_3_PRE_IMPLEMENTATION_AUDIT.md`
- `docs/STAGE_3_WORKFORCE_CONSOLIDATION_IMPLEMENTATION_REPORT.md`

## 14. Tests performed and results

- `npx tsc -b` in `frontend`: exit 0.
- `tests/test_access_control.py::test_default_modules_calendar_for_leaders_only`
- `tests/test_team_confidentiality.py::test_project_timeline_respects_team_confidentiality`
- `tests/test_email_settings.py::test_engineering_calendar_endpoint`
- `tests/test_resource_planning.py`

**8 passed** (20.39s).

Browser, developer admin, `http://localhost:5173`:

- `/workforce` redirected to `/workload`.
- Switcher opened Resource Planning and Calendar, then returned to Workload.
- Workforce stayed the active sidebar item on Calendar.
- Workload filter drawer showed the team control.
- At 1280×800 the switcher right edge was 1241 and page `scrollWidth` was 1265.
- At 1440×900 the switcher right edge was 1401 and `scrollWidth` was 1425.

`frontend/e2e/resource-planning.spec.ts` was updated for the new heading and was not run.

## 15. Regression assessment

Backend resource-planning and calendar tests above passed. Projects, timesheets, finance, and HR code were not modified in this stage. Their screens were not re-tested beyond seeing their sidebar links.

## 16. Risks

A user with only one workforce module sees the title and no toggle. That is intended. A direct link to a forbidden view still uses the old guard.

## 17. Migration

None.

## 18. Deployment

Production was not accessed. The local Vite server and the local API on port 8000 were used read-only.

## 19. Rollback

Revert the files in section 13. No schema change to undo.

## 20. Remaining limitations

- Design Leader, and any account missing one module, was not clicked.
- Playwright resource-planning spec was not executed.
- Resource Planning tabs other than their labels, shift calendar modes, and assignment were not operated.
- Workload and calendar error and empty states were not forced.
- Planning Board role navigation was not re-checked in the browser.

## 21. Final status

**PARTIAL**

The consolidated entry, default Workload view, three-way switch, legacy routes, and both desktop widths were checked for the developer admin. Restricted-role switching and the Playwright spec remain unverified, so this is not a full pass.
