# Reports and analytics consolidation proposal

Phase A recommendation. Not implemented.

## Existing reports

Central hub: `/analytics` (`AnalyticsHubPage`). It loads a catalog from the API and groups at least:

- Engineering Reports: Engineering Reports Suite, Productivity, Resource, Timesheet, Customer, Customer Timesheet Pack.
- Financial Reports: Profit & Loss, Project Profitability, Budget vs Actual, Revenue Trend.
- HR Reports: Team Productivity, Timesheet Completion, Leave (marked future / GreytHR).
- AI Insights placeholders.

Other doors:

- `/reports` — legacy engineering reports, shown when the user has `MODULE_REPORTS` and does not have the analytics module (`buildSectionNavItems` skips `/reports` when analytics is granted).
- `/it/reports` — IT sidebar.
- `/admin/reports` — administration.
- Finance screens that embed commercial figures (dashboard, customer summary). Those are operational views, not a second P&L.
- Management Cockpit (`/management`) — management objectives and KPIs, not the report catalog.
- Predictive Intelligence — forecasts, not a report clone, but it sits in the same Operations group.

## Duplication

Engineering reports can be opened from `/reports` or from the hub, depending on module flags. IT reports are only in IT. Finance numbers exist in Finance and again as Financial Reports. Customer timesheet output exists as Customer Reports and Customer Timesheet Pack. AI insight rows are repeated under three similar titles in `REPORT_META`.

Leave is listed and marked not built. Showing it as a report is clutter.

## Central hub

`/analytics` should be the only sidebar entry for reports. Categories stay owned by the service that calculates them:

| Category | Owner | Hub behaviour |
| --- | --- | --- |
| Engineering and timesheets | Reporting services already behind `/reports` | Link, do not copy formulas |
| Finance | Finance services (`fy_turnover_service`, customer financial summary, P&L) | Link |
| HR | Existing productivity and completion queries | Link; do not add Leave until the product exists |
| IT | IT report endpoints | Link |
| Sales | No sales report suite was found | Do not invent one; account performance stays the finance summary |
| Administration | Audit and import reports | Remain in the admin shell; a hub link is optional and still admin-gated |

Each card needs one description, the owning module, and the permission required. Search already exists on the hub. Keep it.

## Permissions

Hub visibility today follows the reports/analytics modules. Predictive Intelligence and Management Cockpit use `canViewReports` while sitting on the dashboard module. That is report access without a separate predictive module, which is acceptable.

The defect to avoid: making a user open Finance, IT, or HR operations just to run a report. The defect to avoid in the other direction: giving `MODULE_FINANCIAL_PLANNING` or IT manage rights because someone can see a report.

This audit did not enumerate every catalog row’s permission predicate. Before implementation, each hub item needs the check written down. Items the user cannot run should be absent, not disabled teasers, except Leave, which should be removed from the catalog until it exists.

## Calculation integrity

The hub must not recompute revenue, hours, or utilization. Currency rules in the finance audit apply to any report that prints awarded, invoiced, collected, or outstanding figures. Those reports should call `quote_ledger_inr` or `aggregate_customer_financial_summary`, not a third converter.

## Migration

Keep `/reports` and `/it/reports` as URLs. Sidebar entries go away only after the hub links resolve. Exports stay on the current endpoints.

## Risks

- Hiding `/reports` before the hub lists every engineering export.
- Two revenue definitions if a report uses live FX and the dashboard uses the locked revision rate. Standardise on the locked rate for historical documents.
- AI placeholder cards look like delivered reports.

## Priority

Priority 2 for the extra sidebar doors. Priority 1 if a finance report sums native currency while labelling the column INR. That specific report render was not opened in this audit; the service-level risk is documented in `FINANCE_CURRENCY_AND_UI_AUDIT.md`.
