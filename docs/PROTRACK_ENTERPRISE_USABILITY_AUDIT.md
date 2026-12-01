# ProTrack enterprise usability audit

Phase A. Analysis and recommendations only. No application code, database, permission, navigation, or financial formula was changed.

Date of evidence: 1 December 2026. Source reviewed in the workspace. Counts are a read-only query of the developer SQLite file `protrack.db`. The server at `192.168.20.254` was not used for these counts. No department head was interviewed. No usability session was timed. Where a screen was not opened, the finding is limited to the code path.

## Executive summary

ProTrack’s daily engineering work is split across a project list and a Planning Board that already carries the useful operational facts. Workload, resource planning, and calendar are three more doors onto one planning question. Reports have a hub and several side doors. HR is a long sidebar of lifecycle steps plus a help desk that is not an HR task. Sales accounts are the customer master: 971 active customers on this database, not a 14-row list. 216 researched companies were held out of that master on purpose. 514 customers have no sales profile and are still listed.

The finance integrity issue is in the rules, not in a measured wrong invoice on this file. This database has no quotes. Foreign amounts without a locked INR rate are added as zero in customer totals while the total is still labelled INR. FY turnover excludes those quotes and also returns zeros, with a flag. The rate helper’s comment describes the inverse of the arithmetic. No double multiplication was found.

Archiving a customer sets `is_active` false and the accounts grid does not filter on that flag, so the row stays. The delete check ignores sales and finance links.

None of this was fixed in this phase.

## Departments

Detailed notes:

- `docs/usability-review/ENGINEERING_MANAGEMENT_REVIEW.md`
- `docs/usability-review/ENGINEERING_TEAM_REVIEW.md`
- `docs/usability-review/FINANCE_REVIEW.md`
- `docs/usability-review/HR_REVIEW.md`
- `docs/usability-review/IT_REVIEW.md`
- `docs/usability-review/SALES_REVIEW.md`
- `docs/usability-review/ADMINISTRATION_REVIEW.md`

## Navigation

Current groups: Engineering Operations (8 items including both Projects and Planning Board), Operations (Finance, analytics, optional engineering reports, Predictive Intelligence, Management Cockpit), HR (10 items), IT (6), Sales (up to 4), Future Modules (4 disabled), System Administration.

Problems that are visible in `permissions.ts` and `AppSidebar.tsx`: duplicate project entries, three planning entries, report entries in more than one group, a disabled future list for every user, Help Desk under HR, Predictive Intelligence as a peer of Finance, and a second Sales list inside the admin shell.

Proposal: `docs/PROTRACK_NAVIGATION_CONSOLIDATION_PROPOSAL.md`.

## Projects and Planning Board

The board row shows tool number, stage, workers, milestone percent, stored actual/quoted hours, and due date. Part description is absent. Tool number uses `noWrap` in a 54px column, so it can be clipped.

Completion is `batch_calculate_progress` (completed milestones over active milestones, else 0). It is not hours percent.

Quoted hours are `Project.quoted_hours`. The board’s actual hours are the stored column. The timesheet sum is `calculate_hours`, written back only when recalculation or reconciliation runs.

Proposal: `docs/PROJECTS_PLANNING_BOARD_CONSOLIDATION_PROPOSAL.md`.

## Workforce and planning

Workload (`/workload`), resource planning (`/resource-planning`), and calendar (`/calendar`) are separate sidebar items and separate pages. They should become views of one Workforce & Planning item. Leave is not part of these pages. HR has no attendance module. Do not merge the capacity formulas.

## Reports

Hub at `/analytics` with engineering, financial, and HR categories, including a Leave item marked future and repeated AI placeholder titles. Legacy `/reports` remains when the analytics module is not granted. IT and admin have their own report links. Management Cockpit is a separate executive surface.

Proposal: `docs/REPORTS_ANALYTICS_CONSOLIDATION_PROPOSAL.md`.

## HR

Lifecycle pages (onboarding, training, exit, past employees) are peers of the dashboard. Performance is a different module and should stay separate. Skills and the org chart are not HR-module gated. Help Desk should leave the HR group. Do not add Leave or Attendance navigation.

Proposal: `docs/HR_NAVIGATION_CONSOLIDATION_PROPOSAL.md`.

## Sales and customer master

| Fact | Evidence |
| --- | --- |
| 971 customers, all active | `protrack.db` |
| 457 sales profiles, 514 customers without one, 0 orphan profiles | same |
| 216 open exceptions, not in the application | `sales_import_exceptions` |
| 0 sales contacts, 0 activities, 0 quotes | same |
| “Only 14 accounts” | not reproduced; page size default is 25; no 14-row cap |

Held research is linked from the customer page only when the user can configure sales lookups. Sales viewers can miss it.

Proposal and deletion trace: `docs/SALES_CUSTOMER_MASTER_AND_RESEARCH_INTEGRATION_AUDIT.md`.

## Finance and currency

Customer INR totals use `native * locked_inr_per_unit`, and `_inr` returns 0 when the rate is missing. The payload still says reporting currency INR and separately counts unconverted quotes. FY turnover sets `conversion_excluded` instead of mixing a silent zero into a larger sum, but the excluded quote’s own numbers are also zero. The helper comment says “units of transaction currency per INR”; the code returns INR per native unit. Callers follow the code. Invoice lines have no second INR column, so this path is one multiply, not two.

No quote rows exist here, so no screen total was proven wrong.

`docs/FINANCE_CURRENCY_AND_UI_AUDIT.md`.

## IT

The IT sidebar is already six items, with asset views as tabs. Reports and Administration are visible to IT viewers, not only managers. Keep the lifecycle logic. Tighten who sees Administration after a browser check confirms viewers can open imports.

## Dashboards

The engineering dashboard, for the admin role group, loads system health (users, database, services, backups, mail, audit) beside project widgets. Other role groups do not enable that query. System Administration already has `/admin/dashboard`. Split them. Do not add new KPIs. Predictive and management pages are separate dashboards and should not be copied onto the engineering home.

Sales has no dashboard of its own; the work queue and account chips are the operational surface. They are empty of activities on this database.

## Tables

Server lists use `ServerPaginatedDataGrid` and `PaginatedDataGrid`, default page size 25. The accounts grid adds many sales columns (owner, research, qualification, potential, follow-up, activity) whenever sales profile view is on. That is wider than a daily account scan. Default columns should be account code, name, owner, next follow-up, and qualification, with the rest available. Tool numbers and account codes must not use a fixed narrow `noWrap` column. This audit did not measure every grid’s column set.

## Filters and search

The accounts page already has a long filter row (search, country, data quality, type, relationship, owner, potential, qualification, research, follow-up, sort) plus saved views. That is the clearest “too many filters” case in the code read. Other modules were not each opened.

`AppGlobalSearchBar` always navigates to `/projects?search=`. The placeholder says projects, customers, and teams. Customers and teams are not searched. That is a verified behaviour gap, not a request for a new search product.

## Detail pages

Project workspace, customer drawer, sales contact drawer, and IT asset pages do not share one header component. A later standard is: identity line, status, primary actions, then tabs. Do not do that before the navigation merges, or the work is repeated.

## Future modules and unused features

`FUTURE_MODULE_PLACEHOLDERS`: Customer Portal, Procurement, Knowledge Base, Document Management. They are disabled buttons. Knowledge Base also has a real route at `/knowledge`. Predictive Intelligence is a built page (`PredictivePage` tabs) gated by report permission. The recommendation is to hide both the placeholders and the predictive sidebar item, and to keep the predictive route and services until management says otherwise.

## Conflicts

| Topic | Tension | Resolution in this pack |
| --- | --- | --- |
| Board as the only project UI | Designers on the short nav may lose timesheets if Projects replaces the board without a timesheet link | Timesheets stay a top-level item for roles that submit time |
| Hide customers with no sales profile | Would hide 514 accounts | Do not hide them |
| Import 216 research rows so Sales “sees everyone” | Creates a second master and duplicates | Leave them as exceptions until a person links one |
| Sales shows revenue | Finance owns the figures; this database has no quotes | Render the finance summary; do not add a sales calculator |
| Central reports | Departments still work inside Finance, IT, and HR | Hub links; calculations stay in the owning service |
| HR “People” absorbs skills | Skills are used by engineering without the HR module | Visual group only |
| Archive customers | Looks like delete failed | List must honour `is_active` before anyone relies on archive |
| Hide Predictive Intelligence | Some report users may still open it | Keep the URL; remove the sidebar row only after approval |

UI consolidation does not imply one database or one permission set.

## Shared problems

Sidebar length, unlabelled metrics (hours and percent), system information on the operational dashboard, and report doors that do not match report permissions. None of these require a new platform.

## Risks

- Silent INR zeros become visible exclusions and historical charts move.
- Hard delete of a “clean” customer still hits sales or finance foreign keys the check does not know about.
- Promoting research companies without a duplicate check doubles the master.
- A board redesign that keeps the 54px tool-number column fails the readability requirement.
- Hiding routes instead of redirecting breaks bookmarks.

## Priority overview

**Priority 1.** Finance exclusion labelled as a full INR total. Customer archive does not affect the list. Delete check omits sales and finance. Research pool hidden behind lookup configuration. Do not treat “14 accounts” as a defect.

**Priority 2.** One Projects workspace. One workforce entry. One report sidebar entry. System health off the engineering dashboard.

**Priority 3.** HR grouping, IT admin visibility, table and filter standards, detail headers.

**Priority 4.** Icon and spacing consistency after the structure is stable.

Roadmap: `docs/PROTRACK_USABILITY_OPTIMISATION_IMPLEMENTATION_ROADMAP.md`.
