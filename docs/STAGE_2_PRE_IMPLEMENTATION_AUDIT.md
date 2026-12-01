# Stage 2 pre-implementation audit

Date: 1 December 2026. Branch: `rca/shared-regression-recovery`. This inspection was made before the Stage 2 navigation and card changes.

## Existing architecture

Projects and the Planning Board are two frontend surfaces over the same project records.

- `/projects` is `ProjectsPage`, the command center. It loads `getProjectsPaginated`, applies the existing client filters, and renders `ProjectTeamCommandCenter` (grouped, list, or card layout). Create, edit, archive, and delete stay on this page and still use the existing permission helpers.
- `/projects/:id` is the project workspace. It is unchanged.
- `/projects/archived` stays a separate archived-records route.
- `/planning-board` is `PlanningBoardPage` inside `PlanningBoardLayout`. It is a full-screen room display. Data comes from `GET /api/v1/ai/executive-wall`. Columns are company teams, then Active and On hold. Health is the left border. The Planning Board role is forced onto this route by `PlanningBoardGate` and does not have the Projects module.

## Current Projects navigation

`getMainNavItems` builds Engineering Operations from `NAV_MODULE_CONFIG`. Projects (`/projects`) and Planning Board (`/planning-board`) are both in that list. A user sees Planning Board only when `planning_board` is in their modules. That is the Planning Board role, Admin, and executive roles. Engineering managers and designers do not get that module, so they never had a Planning Board sidebar item.

The Planning Board role’s sidebar is only Planning Board and Help Desk. Their landing path is `/planning-board`.

## Planning Board implementation

`ProjectRow` is a four-column grid: `54px` tool number with `noWrap`, stage plus a combined worker line, a bare percent plus `actual/quoted` hours, and the due date. Customer name is on `WallProjectCard` and is not shown. Part description is on `Project` and is not on the card. Designer and surfacer are combined into one line. Progress is `progress_percent` from `batch_calculate_progress`: completed active milestones divided by active milestones, or 0 when there is no active milestone plan. Quoted and actual hours come from `_hours_metrics` on the stored project hours. None of that arithmetic is changed in this stage.

## Projects list implementation

The command center keeps search, the filter drawer, stream cards, classification and quick filters, sorting, and pagination. Layout preference is `list`, `card`, or `grouped`. The page header is “Project Command Center” and, for users who can open the wall, a List / Planning Board toggle that navigates to `/planning-board`. `ProjectBoardList` rows also use `noWrap` on the tool number.

## APIs and services involved

- Project list and mutations: existing project service and command-center APIs.
- Wall: `ExecutiveWallModule` and `WallProjectCard`.
- Progress: `batch_calculate_progress` in `project_calculation_service.py`.
- Hours and health: existing project calculation helpers. Not modified.

## Current project-card fields

Wall card: tool number, customer, designer, surfacer, contributors, team, due date, health, execution status, stage, current milestone, progress percent, quoted hours, actual hours, variance. The row shows tool number, stage, people, percent, combined hours, and due date.

## Current filters and views

Command center filters stay on `/projects`. The wall filters by room team ids (`teams` query and Room teams dialog). Those are different filters and stay separate.

## Calculations that must remain unchanged

Milestone progress formula, project health, execution status, quoted hours, actual hours, timesheet totals, due-date and overdue rules, and finance. This stage only passes through `part_description` and the milestone counts the progress helper already returns.

## Permissions and dependencies

`/planning-board` stays behind `MODULE_PLANNING_BOARD`. `/projects` stays behind `MODULE_PROJECTS`. The Planning Board role cannot be sent to `/projects`; the gate returns them to the wall. Create and edit stay on the command center and keep `canCreateProject` / `canEditProject`.

The wall is also linked from the Projects header. Resource planning and workload remain separate modules. The Planning Board role can still call those read APIs; this stage does not change that.

## Proposed implementation

- Remove Planning Board from the shared Engineering Operations sidebar. Keep one Projects entry.
- For users who have the wall module, `/projects` with no list deep link opens `/planning-board`. `?view=list` and existing filter deep links stay on the command center.
- Put a Planning Board / Projects List switch in both headers. The wall URL remains `/planning-board` so bookmarks keep working.
- Label the Planning Board role’s only engineering entry “Projects”. Their path stays `/planning-board` because they have no Projects module.
- Rebuild the wall row so the tool number wraps, and show part, customer, designer, surfacer, due date, quoted hours, actual hours, and milestone progress with the existing counts.
- Leave the command-center filters, table actions, and calculations in place. Let the tool number wrap on the grouped board rows and label the percent as milestone progress.

## Risks and rollback

Redirecting a bare `/projects` URL to the wall would hide the command center from Admin and executives unless `view=list` is preserved. Deep links must not redirect. The Planning Board role must not be routed through `/projects`.

No migration and no project-data write. Rollback is reverting the Stage 2 files.
