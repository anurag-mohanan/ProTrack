# Projects and Timesheets corrective upgrade — plan

Status: findings from the current repository, verified against code. This document is the pre-implementation record required before the corrective changes.

## Findings

### 1. Report access

Two gates exist and they do not match.

- Opening `/reports` and every `/api/v1/reports` route uses `can_view_reports`: Reports module, the `view_reports` special, or a role in `REPORT_VIEWER_ROLES`.
- The navigation item users actually see is often **Reports & Analytics** (`reports_analytics`). A grant of that module alone did not open report generation.
- Subject scope is a second gate in `resolve_report_authority`. Administrators, executives and unscoped engineering managers are company-wide. Team leaders see led teams. Everyone else, including **HR and Office Administrator**, fell through to own-only even though those roles are given `view_reports` and `export_reports` so they can produce timesheet reports. They could open the page and then generate an empty or forbidden report.
- Excel export stays on the `export_reports` special. Generate (preview) does not require export. That split is already correct and is kept.

### 2. Customer timesheet pack

`build_customer_timesheet_pack` is the customer-facing workbook. The match was an OR of entry customer and project customer, so an entry tagged to Customer A on Customer B's project appeared in both packs. Non-productive rows with no project were included whenever they carried the customer id, which puts internal remarks into a file meant for the customer. Draft and submitted hours were included. Export did not re-check that every project row belonged to the selected customer.

### 3. Project Type and Workstreams

They are not the same field.

- `ProjectType` (`project_types`, `projects.project_type_id`) is the single classification of a project.
- `Stream` is the business line (Mold Design, and so on).
- `Workstream` (`workstreams`, `project_workstreams`) is a many-to-one-or-many portfolio assignment with its own team, lead, dates, hours and health. `ProjectType.default_workstream_id` only suggests which workstream a new project of that type lands in.

Removing Workstreams would drop portfolio ownership that Project Type cannot represent. They stay. The UI must keep both labels distinct. No migration merges them.

### 4. Timesheet approval

`approve_timesheet` / `reject_timesheet` in `timesheet_workflow_service` already record reviewer, time, status and comments on the timesheet and in the activity log. Official hours already use approved sheets only (`app/services/actual_hours.py`). The month grid shows line items, but the approvals inbox links to `/timesheets` with the title "Pending approval" and no employee or line review. Reject from the month grid sends a fixed comment. A dedicated review screen that lists every line before approve or return is still required and is not part of the first code change below.

### 5. Project hold

`ExecutionStatus.on_hold` already exists and can be set from the project edit form, with no reason, date, notes or history. Dashboard attention classified a held project past its due date as overdue before it considered hold. Resource planning already paints held work grey and still schedules remaining open-milestone hours. There is no resume event.

### 6. Actual hours

The authoritative rule is already `official_entry_clause`: non-deleted entries on an **approved** timesheet. Billable and non-billable both count. Submitted is provisional. Draft and rejected are excluded. `recalculate_project` writes `Project.actual_hours` from that sum (split by post-completion type, then added back). Some screens still read the stored column (`get_customer_workload`) while others sum live entries. A stale stored total is the discrepancy, not a second formula. No production database is rewritten by this change. `reconcile_stored_actual_hours` compares the two and does not update rows.

## Implementation in this change

1. Treat HR and Office Administrator report authority as company-wide, matching their compliance timesheet scope.
2. Treat the Reports & Analytics module as enough to open and generate reports. Export stays on `export_reports`.
3. Customer pack: project must belong to the selected customer; a conflicting entry customer is excluded; unassigned non-productive rows are excluded; only approved hours; raise if a loaded project is outside the customer.
4. Dashboard attention: on hold is decided before overdue.
5. `POST /projects/{id}/hold` and `POST /projects/{id}/resume` record the lifecycle on the existing project activity log. Due date changes only when resume sends a revised date. Baseline is not touched.
6. Reconciliation helper for stored versus approved hours. No automatic rewrite of historical totals.

## Explicitly not done in this change

- No merge or drop of Workstreams or Project Type.
- No new timesheet review screen. The existing approve API and month grid remain.
- No change to resource-planning hour spreading for held projects.
- No write to `protrack.db` and no startup job that recalculates every project.

## Risks

- Customer packs that previously showed draft hours or internal non-productive time tagged to a customer will show less. That is the confidentiality rule.
- An entry whose customer tag disagrees with its project is omitted from both packs until the tag is corrected. The hours remain on the timesheet.
- Hold notifications use the existing `workflow_automation` type so no notification enum migration is required.
- Resume restores the status stored on the hold activity. If that activity is missing, resume returns the project to "currently being worked on".

## Tests

- Office Administrator report authority is unrestricted.
- Customer A pack excludes Customer B's project even when the entry is tagged to A. Draft hours are absent.
- Hold then resume keeps the due date and restores the previous status.
- Approved hours of 6 with draft, submitted and rejected neighbours store 6. A forced stored value of 99 is reported as a mismatch and is not corrected by the reconciliation read.
