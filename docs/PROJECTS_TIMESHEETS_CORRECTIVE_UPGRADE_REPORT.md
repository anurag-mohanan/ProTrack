# Projects and Timesheets corrective upgrade — report

Date: 26 November 2026. Plan: `docs/PROJECTS_TIMESHEETS_CORRECTIVE_UPGRADE_PLAN.md`.

## 1. Executive summary

Report generation was failing for people who are allowed to report but have no team portfolio (HR and Office Administrator), and the Reports & Analytics module grant did not open the report API. Customer timesheet packs could include another customer's project when the entry was tagged with the selected customer. Held projects past their due date were still labelled overdue. Hold and resume now record a lifecycle event. Official actual hours were already approved-only; a read-only reconciliation compares that sum with the stored project total and does not rewrite data.

Project Type and Workstreams were not merged. A dedicated timesheet review screen was not built.

## 2. Issue-by-issue results

### Report access — PARTIAL

- Root cause: `resolve_report_authority` treated HR and Office Administrator as own-only. `can_view_reports` ignored the `reports_analytics` module.
- Files: `app/services/reporting/report_authorization.py`, `app/core/permissions.py`, `frontend/src/utils/permissions.ts`.
- Database: none. API: existing report routes, wider subject scope for those two roles only. Export still requires `export_reports`.
- Tests: `test_office_administrator_report_authority_is_company_wide` passed. Designers remain forbidden (`test_designer_forbidden_from_customer_timesheet_pack`).
- Not done: module-action `export` is still not an alias of `export_reports`.

### Customer timesheet reports — PASS for the pack filter

- Root cause: OR match on entry customer or project customer; draft/submitted hours and unassigned non-productive rows were included.
- Files: `app/services/reporting/customer_timesheet_pack.py`, `frontend/src/components/reports/CustomerTimesheetPackPanel.tsx`.
- A row is included only when the project belongs to the selected customer and the entry is not tagged to someone else, or when there is no project, the entry is tagged to this customer, and the work is not non-productive. Status is approved only. A project outside the customer raises `CustomerTimesheetScopeError` before the pack is returned.
- Tests: `test_customer_pack_never_includes_another_customers_project`, `test_customer_timesheet_pack_excludes_draft_hours`, and the existing pack tests passed (11 in the last customer/hold/hours/authority run).
- An entry tagged to Customer A on Customer B's project is omitted from both packs until the tag matches the project. The timesheet row is not deleted.

### Project Type and Workstreams — PASS as a decision, no migration

- They are different. Project Type is one classification. Workstream is a portfolio assignment with its own lead, team, dates and hours. Stream is the business line. No columns were dropped or merged. Historical values are unchanged.

### Timesheet approval — FAIL against the requested review screen

- Root cause of the operational complaint: the approvals inbox links to `/timesheets` and does not open that employee's lines. Approve/reject APIs and the activity log already exist. The month grid can show lines, and reject from that grid still uses a fixed comment.
- No new review screen, no per-line correction flags, no submission-version table.
- Existing rule kept: only approved entries feed official actual hours (`test_only_approved_hours_are_official_and_stored`).

### Project hold — PARTIAL

- `POST /api/v1/projects/{id}/hold` and `POST /api/v1/projects/{id}/resume` in `app/api/v1/projects.py`, logic in `app/services/project_hold_service.py`.
- Requires the same permission as editing the project. Reason must be one of: customer delay, customer feedback pending, missing input, resource constraint, engineering issue, commercial issue, management decision, other.
- Hold does not change the due date or baseline. Resume restores the status saved on the hold activity. A revised due date is applied only when resume sends one.
- History is an existing project activity (`project_updated`) with `event` of `hold` or `resume`. No new table.
- Dashboard attention now classifies on-hold before overdue (`app/services/dashboard_service.py`).
- Owners (design leader and designer, excluding the actor) get a `workflow_automation` notification.
- Test: `test_hold_then_resume_restores_status_and_keeps_due_date` passed at the service layer. The HTTP route and the projects list button were not added. Resource planning still schedules remaining hours for a held project; the block is already grey.

### Actual hours — PARTIAL

- Authoritative rule was already `official_entry_clause` in `app/services/actual_hours.py`. `recalculate_project` stores that sum.
- Added `official_hours_by_project` and `reconcile_stored_actual_hours`. The reconciliation reads only. It does not correct `protrack.db` or any other database.
- Test: draft 3, submitted 4, rejected 5, approved 6. Official and stored actual after recalculate are 6. Setting the stored column to 99 is reported as a mismatch and left at 99.
- Screens that read `Project.actual_hours` (customer workload on the dashboard) can still show a stale cache until something calls `recalculate_project`. That call already runs when a timesheet enters or leaves approved.

## 3. Actual-hours reconciliation

- Method: sum non-deleted entries on approved timesheets by project, subtract from `Project.actual_hours`.
- Projects checked: the test database project only. Production `protrack.db` was not opened and was not modified.
- Discrepancies identified in production: not measured.
- Discrepancies corrected: none. Correction remains `recalculate_project`, which is idempotent for a given set of approved entries.
- Remaining: any project whose stored total was last written before a data fix, until recalculate runs. No batch job was added, because a startup rewrite of every project would change production data without a reviewed correction.

## 4. Permissions

- HR and Office Administrator: company-wide report subjects. They already had view and export specials.
- Anyone with the Reports module, the Reports & Analytics module, or `view_reports` can open and generate reports.
- Export is unchanged: `export_reports` only.
- Designers stay forbidden. Team leaders stay limited to led teams (`test_team_leader_report_authority_led_teams_only` passed in the first run).

## 5. Customer reporting

- Filter is in the SQL match and checked again while loading rows.
- Approved hours only.
- Test evidence: Customer A total 8 hours and tool T-100; Customer B total 0 when the only extra row was A's tag on B's project.

## 6. Project classification

- Not consolidated. No migration. No historical data moved. Both fields remain.

## 7. Timesheet approval

- Workflow, review screen and per-entry return were not implemented. See section 2.

## 8. Project hold

- Service and two POST routes. Due date unchanged unless resume sends a new one. Baseline untouched. Notification uses an existing type. Projects-list action not built.

## 9. Regression results

| Area | Result |
|---|---|
| Customer timesheet pack | PASS (11 tests in the last run, including the pack file) |
| Report authority for Office Administrator, leaders, admin | PASS |
| Hold/resume service | PASS |
| Official versus stored actual hours | PASS |
| Designer denied customer pack | PASS |
| Full projects, finance, forecasting, control tower, resource planning suites | BLOCKED — not run |
| Timesheet month-grid approval UI | BLOCKED — not changed, not browser-tested |
| Projects dashboard hold button | FAIL — not built |

Last command: `python -m pytest` on the four targeted modules plus the office-administrator authority test. 11 passed. An earlier run of those files plus `test_production_permissions.py` was 23 passed and 1 failed. The failure was the customer-pack export filename asserting `PP_` and an ISO date. The current generator already emits `Prosohm_<customer>_Week_<n>_<year>.xlsx`. The assertion was updated to that name. The filename function was not changed.

## 10. Remaining risks

- Stale `Project.actual_hours` until recalculate. No production sweep was run.
- Conflicting customer tags disappear from both customer packs.
- Held projects can still consume resource-planning capacity.
- Approving from the inbox still does not force a line-by-line review.
- Hold from the projects list is API-only.

## 11. Final implementation status

**PARTIAL.** Report scope, customer-pack confidentiality, the hold/resume service, and the actual-hours definition/reconciliation read are in place and covered by the tests above. The timesheet review screen, the projects-list hold action, Workstream consolidation (rejected on purpose), and a full regression run are not.
