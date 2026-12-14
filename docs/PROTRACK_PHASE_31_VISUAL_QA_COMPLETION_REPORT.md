# ProTrack Phase 31 — Visual QA Completion Report

**Status: PASS**

The populated Planning Board, wall-monitor role, Sales customer directory, and Finance navigation were reviewed in an isolated temporary database. No application source was changed in this phase. The git index was empty at the start and is empty at the end.

## 1. Executive summary

The gaps that kept the Master UI/UX Redesign at PARTIAL are closed for the acceptance checks in this phase.

Populated project cards show the project number only. Designer and Surfacer sit on the right, including `Unassigned` when nobody is assigned. A team with only On Hold work stays off the live board. A team with no projects stays off the board and reappears after an active project is assigned to it. Historical and On Hold records remain on Projects List. The wall-monitor role keeps its own light layout and is sent back to `/planning-board` from `/projects`.

The customer directory lists existing active customers first, searches, filters, and paginates. The detail drawer, website and LinkedIn links, contact add, primary-contact change, website edit, and LinkedIn edit were exercised on synthetic records. A view-only user can read customers and cannot add or edit them. Creating a duplicate company name is rejected. Finance remains the parent item for an administrator, with Analytics and Predictive Intelligence as children. `/analytics` and `/predictive` still open. `/finance` is refused for the view-only user.

Frontend typecheck, production build, and the planning-board plus customer-directory tests passed on a temporary SQLite file.

## 2. Starting branch and HEAD

- Branch: `rca/shared-regression-recovery`
- HEAD: `42d2d6af8ac23536b0e9f9dff2787c047a849436`
- Subject: Add new fields to Customer and Contact models, enhance sales navigation, and update permissions

HEAD was not moved.

## 3. Repository state

The index was empty before this phase and is empty after it. Pre-existing unstaged and untracked work was left in place. This phase did not reset, clean, stash, discard, stage, commit, push, merge, tag, or deploy.

`tests/test_finance_currency_rollup.py` was not modified. `PROTRACK_PHASE4` was not changed. The primary `protrack.db` was not opened.

## 4. Reports and implementation reviewed

- `docs/PROTRACK_MASTER_UI_UX_REDESIGN_REPORT.md`
- `docs/PROTRACK_PROJECTS_UI_REDESIGN_REPORT.md`
- `docs/PROTRACK_SALES_CUSTOMER_DIRECTORY_REDESIGN_REPORT.md`
- `docs/PROTRACK_FINANCE_NAVIGATION_CONSOLIDATION_REPORT.md`

The working tree, not those reports alone, was treated as the source of truth. The board lives in `frontend/src/pages/PlanningBoardPage.tsx` inside `ProjectsPage.tsx` for normal users. `/planning-board` still uses `PlanningBoardLayout` without the global sidebar. Finance children are attached in `frontend/src/utils/permissions.ts` and rendered from `AppSidebar.tsx`.

## 5. Test database isolation

Browser API:

- Process: `python -m uvicorn app.main:app --host 127.0.0.1 --port 8094`
- Database file: `C:\Users\anumoh\AppData\Local\Temp\protrack_phase31.db`
- Startup printed `DB_IS_PRIMARY=False`
- `PROTRACK_FX_LIVE=0`
- Vite: `http://127.0.0.1:5177` with `VITE_DEV_API_PROXY=http://127.0.0.1:8094`

Automated tests used a different file, `C:\Users\anumoh\AppData\Local\Temp\protrack_phase31_tests.db`, so pytest did not write the browser database.

Both servers were stopped after the review. The temporary database files were left on disk.

## 6. Synthetic test-data coverage

All names are synthetic. No real customer contact details were used.

Teams: Alpha Live, Bravo Hold, Charlie Empty.

Projects on Active Mills, part description `Synthetic part kept off the board`:

| Tool | Coverage |
| --- | --- |
| P31-BOTH | Active, Designer Nia Designer and Surfacer Omar Surfacer, milestones 1 of 2 |
| P31-DES | Designer only |
| P31-SUR | Surfacer only |
| P31-NONE | Neither assigned; later moved onto Charlie Empty |
| P31-LONG-IDENTIFIER-TOOL-NUMBER-99 | Long identifier, long designer name |
| P31-HOURS | Quoted 980.50, actual 640.25 |
| P31-OPENMS | Incomplete milestones |
| P31-DONEMS | Completed milestones |
| P31-LATE | Due 2026-12-09 |
| P31-BOTH | Due 2026-12-14, also the Coming Up sample |
| P31-HOLD | On Hold, Bravo Hold |
| P31-DONE | Completed, Bravo Hold |
| P31-SECOND | Second active project on Alpha Live |
| Charlie Empty | No projects at seed; received P31-NONE later |
| Bravo Hold | Only On Hold and completed work |

Customers: Active Mills (complete, primary contact, note, many projects), Quiet Works (inactive), Multi Contact Co, No Primary Co, Missing Web Co, Missing LinkedIn Co, and Page Co 00–25 for pagination.

Users: admin, wall monitor (`wall@prosohm.example`, Planning Board role), view only (`viewer@prosohm.example`, `view_sales_profile` only).

## 7. Projects card visual review

Reviewed in the isolated app at 1920×1080, 1440×900, and about 768px wide.

- The card title is the project number. The part description does not appear on the board.
- Due date is on the right. Designer and Surfacer are on the right.
- P31-BOTH showed Quoted 40h, Actual 12h, Milestones 1/2 · 50%, and a progress bar consistent with that count.
- P31-LATE showed Quoted 15h · Actual 8h and date 09-12-2026.
- P31-HOURS showed Quoted 980.5h · Actual 640.2h. The stored values are 980.50 and 640.25. The card rounds to one decimal. Calculations were not changed.
- P31-NONE showed Designer Unassigned and Surfacer Unassigned without breaking the card.
- The long designer name truncates with the existing single-line treatment and does not wrap the card apart.
- At 768px the shell collapses to the menu button. The card still shows number, hours, milestones, date, Designer, and Surfacer.

The 1920 and 1440 screenshot canvas cropped the right side of the board. The 768px capture and the wall-monitor capture show the right-hand Designer and Surfacer column.

## 8. Team visibility validation

Exercised in the UI and with a team change, not only by reading the filter function.

- Alpha Live appeared with active work. After the move it showed 9 active.
- Bravo Hold, which has only On Hold and completed projects, stayed hidden.
- Charlie Empty was hidden while it had no projects.
- `PATCH /api/v1/projects/{P31-NONE}` with only `team_id` set to Charlie returned HTTP 200.
- After reload the board showed 2 team columns. Charlie Empty showed 1 active and P31-NONE. Bravo stayed hidden.
- Projects List (`/projects?view=list`) still shows the part description and the Bravo Hold / P31-HOLD records.
- The wall API still returns empty team placeholders. The UI hides them. That API contract was not changed.

## 9. Late and Coming Up validation

On the desktop board:

- Late: P31-LATE, 09-12-2026, Nia Designer, GREEN.
- Coming Up: P31-BOTH, 14-12-2026, Nia Designer, GREEN.
- P31-DONE is not on the live board.

The panels use `display: { xs: 'none', lg: 'grid' }`. They are not on the 768px layout. That breakpoint was already in the redesign and was not changed. The wall-monitor capture shows the same late and due counts (1 late tool, 1 due within 7 days).

The header count “11 ACTIVE” includes On Hold, because the existing active-status set includes `on_hold`. The column chips exclude On Hold. That calculation was not changed.

## 10. Wall-monitor validation

Signed in as the Planning Board user. The session landed on `/planning-board`. Opening `/projects` returned to `/planning-board`.

- Background `rgb(247, 248, 252)`. Header and cards are light. No dark board surface.
- No Engineering Operations sidebar and no module navigation.
- Header controls are LIVE, Home, the user name, and Sign out.
- Project numbers, dates, Designer, and Surfacer are readable. Unassigned stays on one line.
- Alpha Live and Charlie Empty are shown. Bravo Hold is hidden. The note says teams without active work stay hidden.
- Late and due counts match the board.

The wall layout was not forced into the normal application shell.

## 11. Sales customer directory validation

Default directory: 31 active customers. Quiet Works was absent. Search for `ada@example.com` returned 1 customer, Active Mills.

Status All then page 2 ended with Page Co 20–25 and then Quiet Works, so active customers stay ahead of the inactive customer.

Missing website reduced the list to 28 and included Missing Web Co. Clear filters and pagination work: page 1 does not repeat onto page 2, Previous starts disabled, and page 2 shows a different set (confirmed before the status change as well).

Company, primary contact, and designation are readable. Missing primary contact renders as “No primary contact”. Website and phone are links. The updated website link is `https://active-mills-updated.example/` with `target="_blank"` and `rel="noopener noreferrer"`.

At 390px the filters stack, the table keeps Company frozen in view, and Email continues on a horizontal scroll.

## 12. Sales detail and editing validation

The Active Mills drawer showed company identity, industry, location, customer since, primary contact, other contacts, related P31 projects, the synthetic note, and an empty recent-activity state.

Edits on the synthetic record:

- Website saved to `https://active-mills-updated.example` and shown in the drawer.
- LinkedIn saved to `https://www.linkedin.com/company/active-mills-updated` and shown in the drawer.
- New contact “Casey Example” was added.
- Make primary moved Casey Example ahead of Ada Example. The directory then showed Casey Example as the primary contact.
- `POST /api/v1/sales/customers` with the existing name `Active Mills` returned HTTP 422.
- The view-only user sees the directory and the drawer, and does not see Add Customer, Update customer, Add contact, or Add note.
- The same view-only token received HTTP 403 on customer create.
- `/finance` for that user redirected to `/dashboard`.

Owner is still a user-id field. Column show/hide exists; drag reorder does not. Those were already known and were not built in this phase.

## 13. Finance validation

As admin, the sidebar has one Finance item. Analytics (`/analytics`) and Predictive Intelligence (`/predictive`) are its children. They are not separate top-level Operations entries. Both direct routes opened. Analytics title was Analytics. Predictive title was Predictive Intelligence.

A user without the Finance module and with report access sees the existing fallback label “Analytics & Predictive Intelligence”, with the same two children. That user does not also see a Finance parent.

No finance service, finance panel, or finance test was edited. No financial calculation was changed.

## 14. Responsive review

- Projects: 1920, 1440, and about 768. Sidebar at desktop; menu button at phone width. Cards stay compact.
- Customers: desktop drawer and 390px directory. Identity and primary contact remain visible; later columns scroll horizontally.
- Predictive Intelligence at 390px keeps the forecast notice, refresh action, and portfolio cards. The header title truncates to “Predictive Intellig…”.
- Late and Coming Up panels are desktop/large only.

Pearl-white surfaces, navy text, and the existing cyan/violet accents are consistent across Projects, the wall board, Customers, and Predictive. No extra visual treatment was added.

## 15. Screenshots

Saved outside the repository by the browser tool:

- `phase31-board-1920.png`
- `phase31-board-1440.png`
- `phase31-board-768.png`
- `phase31-wall-monitor.png`
- `phase31-wall-role.png`
- `phase31-customer-drawer.png`
- `phase31-customers-phone.png`
- `phase31-customers-phone-table.png`
- `phase31-predictive-phone.png`

Directory: `C:\Users\anumoh\AppData\Roaming\Cursor\browser-screenshots\`

## 16. Automated test results

Command:

`python -m pytest tests/test_planning_board.py tests/test_sales_customer_directory.py -q --tb=line`

Environment: `PYTHONDONTWRITEBYTECODE=1`, `PROTRACK_FX_LIVE=0`, `DATABASE_URL` pointed at `protrack_phase31_tests.db`.

Result: **19 passed**, 121 warnings, 48.17s, exit code **0**. No failures.

The warnings are existing deprecations (`datetime.utcnow` in dependencies and app code). They were not introduced here.

## 17. Frontend typecheck and build

- `npx tsc -b --pretty false` in `frontend`: exit code **0**.
- `npm run build` in `frontend`: exit code **0**, built in 1.18s.
- npm printed `Unknown env config "devdir"`.
- The build printed existing MUI `isFirefox` / `isJSDOM` import warnings and the existing chunk-size warning.

## 18. Defects found and corrections made

No application file was changed.

Observed behavior, left as-is:

Moving P31-NONE with a team-only PATCH returned HTTP 200 and then stored `actual_hours` of 0. Quoted hours stayed 40. Designer and Surfacer stayed unassigned, which matched the seed. Every other P31 project still has its seeded actual hours. `CRUDProject.update` calls `recalculate_project`, which sets `project.actual_hours` from `calculate_hours` (approved timesheet totals). This disposable project had no approved entries, so the stored 10 became 0. That is existing project-calculation behavior, not a card-layout defect. It was not changed, because changing it would alter project business rules.

Display rounding of 640.25 to `640.2h` was also left unchanged.

## 19. Changed-file list

This phase added only:

- `docs/PROTRACK_PHASE_31_VISUAL_QA_COMPLETION_REPORT.md` (untracked, not staged)

No other file was created or edited by this phase.

## 20. Remaining limitations

- Hours on cards use one decimal place.
- Late and Coming Up panels are hidden below the large breakpoint.
- The active KPI includes On Hold; the live columns do not.
- Any project update recalculates stored actual hours from approved time. A team-only change can replace a manually seeded actual-hours value.
- Customer column drag reorder, searchable owner assignment, and a customer-since range control are still absent. They were already reported and were outside this validation phase.
- At phone width the Predictive Intelligence title truncates and the customer email column needs horizontal scroll.

## 21. Final acceptance assessment

**PASS**

Populated cards, number-only display, Designer and Surfacer placement, missing assignments, team hiding and reappearance, On Hold and historical access, Late and Coming Up, the global sidebar, and the separate wall-monitor role were confirmed.

The customer directory, existing-before-inactive order, search, filters, pagination, drawer, safe website and LinkedIn links, multiple contacts, primary-contact change, website and LinkedIn edits, duplicate rejection, and view-only restrictions were confirmed.

Finance stays the parent for an administrator. Both children and both direct routes work. The view-only user does not get a Finance parent and is redirected away from `/finance`.

Typecheck, production build, and the 19 targeted tests passed on temporary databases. Pre-existing work is intact. The git index is empty.
