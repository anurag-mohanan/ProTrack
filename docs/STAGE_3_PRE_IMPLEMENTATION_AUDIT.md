# Stage 3 pre-implementation audit

Date: 1 December 2026. Branch `rca/shared-regression-recovery`. Working tree already contains uncommitted Stage 1 and Stage 2 edits. This audit did not change application code. Production was not opened.

## Current architecture

Workload, Resource Planning, and Calendar are three routes inside `MainLayout`. Each route keeps its own page component, API calls, and permission gate. There is no shared workforce shell.

| View | Route | Page | Gate |
| --- | --- | --- | --- |
| Workload | `/workload` | `WorkloadPage` | `canViewWorkload` → module `workload` |
| Resource Planning | `/resource-planning` | `ResourcePlanningPage` | `canViewResourcePlanning` → module `resource_planning` or special `view_resource_planning` |
| Calendar | `/calendar` | `EngineeringCalendarPage` | module `calendar` |

`NAV_MODULE_CONFIG` in `frontend/src/utils/permissions.ts` emits one Engineering Operations item per module. `getMainNavItems` shows an item only when that module is granted. The Planning Board role returns early and does not receive these three items.

Default role modules (`app/core/access_control.py`):

- Admin and executives: all three modules.
- Engineering Manager: all three.
- Design Leader: workload and calendar, not resource planning.
- Designer, Senior Designer, Junior Designer, Surfacer: none of the three.
- Planning Board role: only `planning_board`. `canViewWorkload` and `canViewResourcePlanning` return true for that role, but `PlanningBoardGate` keeps the role on `/planning-board`.

Holiday calendar (`/admin` holiday page) and the shift calendar inside Resource Planning are different screens. They are not the Engineering Calendar nav item.

## Workload

`WorkloadPage` reads:

- `fetchDesignerWorkload` (`/api/v1/dashboard/workload`)
- `fetchResourcePlanningGrid` at week granularity
- `fetchDashboardSummary`
- team lookup, applied only as a client-side filter

The page shows a KPI strip, a team filter drawer, an allocation heatmap, team utilization, a local three-month bar built from existing quoted/actual totals, and a designer table. There is no search, sort control, or pager. Loading and error states come from the workload query. An empty filter result uses `EmptyState`.

The monthly bar is already an on-page estimate. It is not a new capacity service. This stage will not change it.

## Resource Planning

`ResourcePlanningPage` is a tabbed workspace: Capacity & projects, Shifts & people, Computers & software, Forecast, Skill match, Reports, Data quality. The grid query uses team and granularity filters. Assigning a designer calls `assignProjectDesigner` after the existing skill-fit check. Shifts, IT readiness, packages, and forecasts stay in their current components and services (`resource_planning_service`, `resource_shift_service`, `resource_assignment_service`, `resource_allocation_engine`).

The shift panel has its own Day / Week / Month control and a button labelled Calendar. That button is not the Engineering Calendar route.

## Calendar

`EngineeringCalendarPage` loads `fetchProjectTimeline` and draws a Gantt from created date to due date. The window is 90 days back and 180 days forward, computed in the page. Bars group by team. Clicking a bar opens the project milestone tab. Completed bars sit in a collapsed section. There is no leave or attendance event source.

`PageHeader` does not render its `title` prop. The calendar title is expected from the top bar, but `/calendar` is missing from `ROUTE_LABELS`, so the top bar currently falls through to “Dashboard”.

## Models, APIs, and calculations

No workforce table or calculation is owned by the navigation labels. Relevant services stay as they are:

- Workload rows: dashboard workload endpoint.
- Capacity grid, assignments, shifts: resource-planning and resource-shift APIs.
- Timeline bars: `calendar_service` / `GET` project timeline.
- Timesheets remain the source of logged hours. This stage does not call or change timesheet write paths.

Filters that exist today are local React state, not URL state. Switching routes will remount the page. That is the current routing model.

## Permissions and dependencies

Route guards stay on the existing paths. Dashboard KPI cards and `portalAccess.ts` link to `/workload` and must keep working. `frontend/e2e/resource-planning.spec.ts` expects an h5 “Resource Planning” and, on the shifts tab, a button named Calendar. A workspace switcher must not reuse that accessible name.

Other modules (projects, timesheets, finance, HR, reports) do not import these page components.

## Proposed consolidation

- Replace the three sidebar items with one **Workforce** item, shown when the user can open at least one of the three views.
- Default view is **Workload** when that module is granted. It is the team-wide overview (people, utilization, allocation heatmap). Resource Planning is the assignment tool. Calendar is the project timeline. Design Leaders have Workload, so they land there. A grant that has only Resource Planning or only Calendar lands on that remaining view.
- Keep `/workload`, `/resource-planning`, and `/calendar`. Add `/workforce`, which redirects to the default view the user is allowed to open.
- Put a compact title and a view switcher on each existing page. Hide a switcher option the user cannot open. Leave route guards in place for direct links.
- Highlight Workforce for all three routes.
- Set the top-bar label for these routes to Workforce, including the calendar route that currently has no label.
- Do not change APIs, calculations, assignments, or schema.

## Risks

- Design Leaders must not see a Resource Planning switch that their module does not allow.
- The shifts “Calendar” button must stay distinct from the workspace switch.
- The resource-planning e2e looks for the old h5 and must be updated with the title change.
- Planning Board role navigation stays on Projects and Help Desk.

## Rollback

Revert the frontend navigation, header, redirect, breadcrumb labels, and the e2e title assertion. No migration to roll back.
