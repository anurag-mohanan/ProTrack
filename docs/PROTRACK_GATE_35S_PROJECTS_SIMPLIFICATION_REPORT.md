# Gate 35S — Projects Planning Board Simplification

Status: **PARTIAL**

Projects opens into the simplified Planning Board inside the global shell, and the card shows only the four required groups. The gate is PARTIAL because On Hold was not seeded in the browser, and the theme audit could not verify QA, MDES, or the interiors of Analytics, Predictive Intelligence, HR, IT, and Admin.

## Starting and ending HEAD

- Branch: `cursor/customer-directory-search-since`
- Starting HEAD: `29b9d79bad64969fb1d835048469435250a0fb3e`
- Ending HEAD: `29b9d79bad64969fb1d835048469435250a0fb3e`
- Subject: Let the customer directory assign owners by name and edit contact details.
- Index: empty. Nothing staged, committed, pushed, or deployed.

Pre-existing working-tree changes were left untouched.

## Routes and navigation

- Sidebar Projects still points at `/projects`.
- `/projects` already rendered `PlanningBoardPage` inside the application shell when the user can open the planning board and the query is not `view=list`. That remains the default.
- Projects List stays at `/projects?view=list`. The list’s Planning Board control now returns to `/projects` instead of `/planning-board`, so it no longer drops the user into the wall monitor.
- `/planning-board` is unchanged: `PlanningBoardLayout` only, no global sidebar.
- Project cards navigate to the existing `/projects/:id` workspace.
- Archived projects remain at `/projects/archived`.

## Exact card fields

Each planning-board card, including the Late and Coming up rails, shows only:

1. Tool number, as the primary identifier.
2. Designer name, or **Unassigned**.
3. Completion percentage, with the label Complete and a thin progress bar.
4. Quoted versus actual hours, labeled `Q {quoted}h / A {actual}h`.

Removed from the card only: project name, part description, customer, priority, status badge, health-colored border, milestone text, due-date label, and surfacer. Those fields remain on the project record and in the project workspace.

A missing quoted or actual value renders as `—`. A stored zero still renders as `0`, because that is the stored value.

Team headers still show the team name, active count, engineering manager, design leader, and existing hold / health counts. The KPI strip still shows Active, Late MS, Late tools, Due 7d, and G / Y / R. Those are board controls, not card fields.

## Q vs A source

- Quoted hours: `Project.quoted_hours`, passed through `_hours_metrics` in `app/services/ai/modules/executive_wall.py`.
- Actual hours: `Project.actual_hours`, from the same function.
- Completion: `batch_calculate_progress` in `app/services/project_calculation_service.py`, which is completed active milestones divided by total active milestones. The card uses `progress_percent` from that result. No new formula was added.
- Designer: `Project.designer_id`, resolved by `_batch_worker_names`.

The wall API still turns a missing numeric hours field into 0 before it reaches the card (`getattr(..., 0) or 0`). The card does not invent a second zero on top of a null. This gate did not change that backend conversion.

## Behaviour preserved

- Team columns and room filter.
- Active projects stay visible. `teamHasActiveProjects` still hides a team with no active projects in the UI only. The API still returns empty team placeholders.
- A team reappears when it has an active project.
- On-hold projects remain a subcategory inside a team that also has active work, and on-hold-only teams stay off the active board.
- Projects List remains the record view for historical and on-hold access.
- Late and Coming up panels remain. Their rows use the same four fields; the panel titles still identify late and upcoming work.
- Wall Monitor keeps its own light header (LIVE, Home, Sign out) and does not mount the global sidebar.

## Files changed in this gate

- `frontend/src/pages/PlanningBoardPage.tsx`
- `frontend/src/pages/ProjectsPage.tsx`
- `frontend/src/theme/prosohmColors.ts`
- `docs/PROTRACK_GATE_35S_PROJECTS_SIMPLIFICATION_REPORT.md` (this file)
- `docs/PROTRACK_THEME_APPEARANCE_AUDIT_REPORT.md`

`prosohmColors.ts` only replaces the leftover teal hover, selected, and sidebar-active washes with the blue accent `#2878E5`, and updates the file comment so it matches that palette.

## Browser evidence

Isolated API `127.0.0.1:8100` and Vite `127.0.0.1:5181`, disposable database `protrack_gate35s_browser.db`. Signed in as the disposable admin. Viewport 1440×900.

- Sidebar Projects opened `/projects` directly on the Planning Board. Body background `rgb(247, 248, 252)`, text `rgb(24, 43, 73)`. Global sidebar links were visible, including Projects.
- Card text: `G35S-1`, Designer `Admin User`, `0%` Complete, `Q 320h / A 240h`.
- Page text did not include `Hidden Customer`, `Surfacer`, or `Empty Team`.
- The card opened `/projects/fe24b41f-2990-4381-b659-ea39cb0056f2`. The workspace still showed the part description, customer, surfacer, and quoted 320 hrs.
- `/projects?view=list` stayed in the shell and included `G35S-1` and Projects List.
- `/planning-board` showed Projects LIVE, Home, and Sign out, with no Engineering Operations sidebar. The same four card fields were present. Empty Team was hidden.
- After the disposable project was moved onto Empty Team, reload showed Empty Team and hid Active Team. The card remained.
- Finance expanded to Analytics (`/analytics`) and Predictive Intelligence (`/predictive`).
- `/sales/customers` loaded. The page text did not include Pipeline.

The workspace header showed Actual `0 hrs` while the board showed `A 240h`. The board reads stored `Project.actual_hours`. The workspace header was not changed in this gate and appears to display a timesheet total. No timesheets were seeded.

## Test results

- `python -m pytest tests/test_planning_board.py -q --tb=line` against `sqlite:///C:/Users/anumoh/AppData/Local/Temp/protrack_gate35s_board.db`: **15 passed**, exit 0, 40.03s.
- `npx tsc -b --pretty false` in `frontend`: exit 0.
- `npm run build` in `frontend`: exit 0, built in 1.18s.
- No separate frontend unit test covers the planning-board card.
- Full-suite pytest, ESLint, and PostgreSQL were not run. ESLint was already failing before this gate and was left alone.

## Remaining issues

- On-hold and archived records were not clicked in the browser. The list route and the existing hide rule were verified; a dedicated on-hold row was not.
- Workspace Actual hours can disagree with the board’s stored `actual_hours` when no approved timesheets exist. Not changed.
- QA and MDES have no routes. Analytics, Predictive Intelligence, HR, IT, and Admin interiors were not opened in this pass. See the theme audit.
- Unrelated dirty files (finance labels, opportunity modules, allocation filter, HTTP 409 handler) remain unstaged and unmodified by this gate.
