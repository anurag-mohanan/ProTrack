# Projects and Planning Board consolidation proposal

Phase A recommendation. Not implemented.

## Current Projects experience

`/projects` is the list and the create/archive entry. `/projects/:id` is the workspace (milestones, assignments, edits, and the rest of the project record). Archived projects are at `/projects/archived` and are already omitted from the primary sidebar.

## Planning Board

`/planning-board` renders `PlanningBoardPage`. Cards come from the executive-wall payload (`app/services/ai/modules/executive_wall.py`).

Each `ProjectRow` is a grid: 54px tool number (`noWrap`), stage plus workers, percent plus `actual/quoted` hours, due date. Health is a left border. On-hold rows are separated. Customer name is on the model and is not shown on the row. Part description is not on the row.

The tool number is not guaranteed to be fully visible. The column is 54px and the text does not wrap.

## Consolidation

One sidebar item, **Projects**, whose default view is this board. The current list becomes “List”. Archive remains a filter or a secondary view, not a third module. `/projects/:id` stays the detail record. `/planning-board` should redirect to the board view so existing links survive.

Do not remove project actions. Move create to the compact toolbar. Leave edit, milestones, changes, holds, and assignments on the detail page.

## Card

Recommended visible set, using fields that already exist:

1. Tool number, full value, no clipping. Allow the column to grow or wrap the number onto its own line.
2. Part description (`Project` already has `part_description`; the wall card does not currently pass it).
3. Designer, and surfacer when present (`contributor_names` already does this). If both exist, show “Designer · Surfacer”, not a new assignment model.
4. Quoted hours and actual hours, labelled, not only `12/40h`.
5. Completion percent with the definition “milestones completed”.

Remove from the default card: due date as a peer of the number, stage text, health words, and any financial amounts. Health can remain a thin status colour. Due date and stage stay on the detail page and in a optional “late” filter.

## Quoted versus actual hours

- Quoted: `Project.quoted_hours`.
- Actual, authoritative sum: `calculate_hours`, from official timesheet entries via `hours_by_post_completion_type` (original plus additional work, rework, customer change, and internal correction).
- Board today: stored `Project.actual_hours`, updated when `recalculate_project` or timesheet reconciliation runs.

The proposed card should use the same numbers the board uses today, and the UI should not imply they are recomputed on every paint. A later implementation may call the existing batch hours function. It must not add a second formula.

## Completion

`batch_calculate_progress`: completed active milestones / active milestones, otherwise 0%. This is the authoritative percent. It is not percent of hours. If a project has no milestone plan, the card shows 0% and that is a data condition, not a new metric to invent.

Hours consumed (`actual / quoted`) may be shown only if it is labelled as hours, not as completion.

## Toolbar

One row: search, a small set of filters (team, designer, on hold, late), sort, view (board / list), create. Advanced filters collapsed. The board does not need the full project-list filter set on the default view.

## Detail layout

Keep the workspace. Apply the shared detail pattern later: compact header (tool number, part, customer, status), primary actions, then tabs for plan, hours, people, and history. Do not drop tabs in the consolidation phase.

## Filters and search

Global search currently forces `/projects?search=`. After consolidation it should open the Projects workspace search, which includes the board’s project set, not a different visual that staff do not use.

## Risks

- 54px tool numbers are already clipping. A redesign that keeps `noWrap` in a fixed column fails the requirement.
- Staff roles labelled “My Projects” must default to their jobs, not the full company board.
- Planning-board-only roles must not gain create/archive.
- Stored actual hours can lag timesheets until reconciliation runs.

## Dependencies

Navigation proposal. Timesheet reconciliation. Milestone plans (completion is meaningless without them).

## Implementation sequence

1. Pass part description through the existing wall card and stop clipping the tool number.
2. Add board/list as views of one route, with redirects.
3. Remove the extra sidebar item.
4. Only then restyle the card and toolbar.
5. Do not change `calculate_hours` or `batch_calculate_progress` in this work.
