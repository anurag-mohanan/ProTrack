# Stage 2 projects workspace implementation report

Date: 1 December 2026. Branch: `rca/shared-regression-recovery`. No commit was made.

Status: **PARTIAL**

## 1. Executive summary

Projects is now the only Engineering Operations entry for project browsing. Users who can open the Planning Board land on that board from Projects. The command center remains the Projects List, reached with `?view=list` or from the header switch. The wall URL `/planning-board` still works. Wall cards show the tool number without a 54px clip, plus part, customer, designer, surfacer, due date, quoted hours, actual hours, and milestone progress from the existing calculation.

The on-screen workspace was not clicked. The local browser was on the login page, and no credentials were used. Production and the server at `192.168.20.254` were not updated.

## 2. Pre-implementation audit

`/projects` is the command center. `/planning-board` is a separate full-screen wall fed by `GET /api/v1/ai/executive-wall`. Team columns split Active and On hold. Progress is `batch_calculate_progress`: completed active milestones divided by active milestones, or 0 when there is no active plan. The Planning Board role is locked to `/planning-board` and does not have the Projects module. Engineering managers and designers do not have the planning-board module, so they never had that sidebar item.

Details are in `docs/STAGE_2_PRE_IMPLEMENTATION_AUDIT.md`.

## 3. Navigation changes

Planning Board was removed from `NAV_MODULE_CONFIG`. Admin and executive users no longer see a second sidebar item.

The Planning Board role’s entry is labeled **Projects** and still opens `/planning-board`. `PlanningBoardGate` is unchanged, so that role is not sent to `/projects`.

For everyone else, the Projects item stays `/projects`. While that user is on `/planning-board`, the Projects item stays highlighted.

## 4. Projects workspace

The command-center title is **Projects**. Users with the planning-board module who open `/projects` without `view=list` and without an existing filter deep link are sent to `/planning-board`. `?view=list` and links that already carry search, status, stage, team, customer, due, completed, or lifecycle stay on the list.

Both headers use the same switch: **Planning Board** and **Projects List**. The list switch is hidden when the user cannot open Projects. Create Project and Archived stay on the list and still follow the existing permission checks.

## 5. Planning Board changes

The board is still team columns, then Active and On hold. Health is still the left border. Room teams, late tools, and upcoming deliveries are unchanged.

Each card now shows:

- Tool number, wrapping, with the full value in a tooltip.
- Part description, up to two lines, when the project has one.
- Customer.
- Designer, or Unassigned.
- Surfacer, or a dash.
- Due date, using the existing date format.
- Quoted hours and actual hours, labeled separately.
- Milestone progress. When the plan has milestones this is `Milestones completed/total · percent`. When it does not, the card says `Milestones — no plan` and the percent stays 0.

`part_description`, `completed_milestones`, and `total_milestones` were added to the wall card. The counts come from `batch_calculate_progress`. The formula was not changed. Original amounts, hours, and dates were not rewritten.

The room layout still scrolls horizontally when there are more than four team columns.

## 6. Projects List changes

Search, the filter drawer, stream cards, classification filters, sorting, pagination, open, create, edit, archive, and delete are the same functions as before. The filter drawer was already the compact pattern, so it was not replaced.

Grouped board rows let the tool number wrap. The progress line is labeled `Milestones`. The hours cell reads `Q` and `A`. The table column header is **Milestones**, and its tooltip says the percent is milestone progress, not hours progress.

## 7. Data and calculation integrity

- Project records were not changed.
- No database migration was added.
- Milestone, health, status, quoted-hour, and actual-hour calculations were not modified.
- The wall response gained three display fields. No request contract was changed.
- Permissions were not widened or narrowed.

## 8. Files changed

- `app/schemas/ai.py`
- `app/services/ai/modules/executive_wall.py`
- `frontend/src/utils/permissions.ts`
- `frontend/src/components/layout/AppSidebar.tsx`
- `frontend/src/layouts/PlanningBoardLayout.tsx`
- `frontend/src/pages/ProjectsPage.tsx`
- `frontend/src/pages/PlanningBoardPage.tsx`
- `frontend/src/components/projects/ProjectWorkspaceViewSwitch.tsx`
- `frontend/src/components/projects/command-center/ProjectBoardList.tsx`
- `frontend/src/components/projects/ProjectTable.tsx`
- `frontend/src/types/Ai.ts`
- `tests/test_planning_board.py`
- `docs/STAGE_2_PRE_IMPLEMENTATION_AUDIT.md`
- `docs/STAGE_2_PROJECTS_WORKSPACE_IMPLEMENTATION_REPORT.md`

## 9. Testing evidence

Passed:

- `tests/test_planning_board.py` and `tests/test_project_lifecycle.py`: **26 passed** in 67 seconds. The wall test checks part description, milestone counts, and that completed milestones are not greater than the plan size.
- `npx tsc -b` in `frontend`: **exit 0**.

Not run:

- A logged-in click through Projects, the view switch, the list, filters, and a project card.
- Desktop and smaller-laptop layout.
- Playwright. There is no existing spec for this workspace.

Blocked:

- Browser check. `http://localhost:5173/login` was the only open tab. No login was performed.
- The API already listening on port 8000 was not restarted, so a live wall response was not re-read from that process.
- The server at `192.168.20.254` was not published.

Failed: none in the tests that ran.

## 10. Regression assessment

No failed test in the planning-board or project-lifecycle modules. Designers and engineering managers still open the command center, because they do not have the planning-board module. That is the existing permission rule.

The grouped list row no longer prints the hours variance percent. The hours color still follows the same over/under comparison.

## 11. Deployment considerations

- Branch: `rca/shared-regression-recovery`.
- Commit: none.
- Migration: none.
- The frontend dev server will pick up the React changes on reload. The API must be restarted before the new card fields appear from port 8000.
- The IIS frontend was not published.
- Rollback is reverting the files in section 8. There is no data change to undo.

## 12. Final status

**PARTIAL**

The navigation consolidation, the view switch, and the card fields are in the code. Typecheck passed, and the planning-board and project-lifecycle tests passed. The workspace was not exercised in a logged-in browser, and the running server was not updated.
