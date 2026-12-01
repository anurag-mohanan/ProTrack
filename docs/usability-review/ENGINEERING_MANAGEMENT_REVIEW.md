# Engineering Management review

Phase A audit only. No application changes were made.

Evidence is from the current source and a read-only query of the developer database `protrack.db` on 1 December 2026. The server database was not queried. No department-head interviews or timed click tests were performed.

## Existing functionality audited

- Projects list and project workspace (`/projects`, `/projects/:id`).
- Planning Board (`/planning-board`), backed by the executive-wall card payload.
- Timesheets, workload, resource planning, and calendar as neighbouring navigation.
- Milestone progress (`batch_calculate_progress`).
- Quoted and actual hours (`Project.quoted_hours`, `Project.actual_hours`, `calculate_hours`).
- Dashboard cards for an engineering-manager role group.

## Screens and navigation reviewed

Engineering Operations sidebar, from `NAV_MODULE_CONFIG`:

| Entry | Path |
| --- | --- |
| Dashboard | `/dashboard` |
| Projects | `/projects` |
| Timesheets | `/timesheets` |
| Workload | `/workload` |
| Resource Planning | `/resource-planning` |
| Calendar | `/calendar` |
| Planning Board | `/planning-board` |
| Assistant | `/assistant` |

Archived projects are intentionally omitted from this strip. They remain at `/projects/archived`.

## Usability problems

- Projects and Planning Board are two primary entries for the same portfolio. The board is the compact operational view. The project list is a second visual system for the same records.
- The board card already shows tool number, stage, workers, completion percent, actual/quoted hours, and due date. It does not show part description. The tool number sits in a 54px column with `noWrap`, so a longer number can be clipped.
- Customer name is loaded onto the wall card model but is not rendered on `ProjectRow`. Stage and health colour are shown instead. That is denser than a decorative card, but it is not the “number, part, designer, hours, percent” set requested for daily management.
- Completion on the board is milestone count completed divided by active milestones (`project_calculation_service.batch_calculate_progress`). A project with no milestones shows 0%. That is an authoritative milestone ratio, not a hours-based or manager-entered percent. It is reliable only when the milestone plan is complete.
- Board hours use the stored `Project.actual_hours` and `Project.quoted_hours` (`executive_wall._hours_metrics`). The timesheet-derived recalculation lives in `calculate_hours` / `recalculate_project` and is not run when the board is rendered. If reconciliation has not run, the board can lag the timesheet ledger. This audit did not compare stored hours with timesheet sums row by row.

## Redundant functionality and clutter

- Workload, Resource Planning, and Calendar sit beside Projects and the Planning Board. Managers cross three screens to answer “who is on this job, are they free, and what is on the calendar”.
- The engineering dashboard still offers “new project” and “assign designers” routes into `/projects`, while the preferred daily surface is the board.
- Assistant is a full sidebar item next to operational tools.

## Workflow inefficiencies

Opening a project from the board is the right depth model: the board is an overview, the workspace holds milestones, assignments, changes, and actions. The inefficiency is getting to the board, not the lack of a detail page.

Create, edit, and archive remain on the project list and workspace. Those must stay reachable after any consolidation. They should not all be painted on every board card.

## Data integrity

- Quoted hours: `Project.quoted_hours`.
- Actual hours, authoritative recalculation: official timesheet entries split by post-completion type (`post_completion_work.hours_by_post_completion_type`), summed in `calculate_hours`, written back by `recalculate_project` and timesheet reconciliation.
- Board display: stored column, not the live sum.
- Completion: milestone status ratio, not hours consumed.

Local database: 24 projects, 24 not soft-deleted. No further project-health sample was taken.

## Permission issues

Planning Board is its own module. A role can be granted Projects without the board, or the reverse. Designer-facing roles use a reduced nav (Planning Board and Help Desk) when `isPlanningBoardRole` applies. Consolidation has to keep that split, or designers lose the board or gain the full project list.

## Proposed consolidations

Make the Planning Board the default Projects workspace. Keep the current list as a view, not a second sidebar item. Keep `/projects/:id` as the full record.

Do not invent a new completion formula. If management needs “percent of quoted hours used”, label it as hours consumed (`actual / quoted`) and keep milestone completion as a separate figure.

## Risks

- Hiding `/projects` without a list view removes search, create, and archive entry points.
- Showing stored actual hours as if they were live timesheet totals overstates freshness.
- Treating milestone percent as overall project completion overstates certainty when milestones were never planned.

## Priority

Priority 2 for navigation consolidation. Priority 1 only for the hours-freshness gap if a later comparison shows stored hours diverging from timesheets. That comparison was not run.

## Dependencies

Workforce consolidation, report links that still point at `/projects`, and the planning-board role gate.
