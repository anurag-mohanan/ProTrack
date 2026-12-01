# Stage 4 pre-implementation audit

Date: 1 December 2026. Branch `rca/shared-regression-recovery`. Working tree already contains uncommitted Stage 1–3 edits. This audit did not change application code. Production was not opened.

## 1. Report pages

| Surface | Route | What it is |
| --- | --- | --- |
| Analytics hub | `/analytics` | `AnalyticsHubPage`. Loads `GET /api/v1/analytics/catalog` and renders category tiles. |
| Engineering reports | `/reports` and `/reports?tab=` | `ReportsPage`. Nine tabs: Engineering Performance, Quote-to-Delivery, Control Tower, Forecasts, Timesheet Reports, Operational Overview, Project Hours, Team Reports, Customer Timesheet Pack. Older slugs alias onto these tabs. |
| Finance reports | `/finance`, `/finance/reports`, `/finance/budgets` | Existing Finance workspace. Not a separate sidebar report list. |
| HR signals | `/hr` | HR dashboard. Catalog links Team Productivity and Timesheet Completion here. Leave and Attendance are marked future. |
| Predictive Intelligence | `/predictive` | Separate forecast workspace. |
| Management Cockpit | `/management` | Separate management workspace. |
| IT reports | `/it/reports` | IT Operations only. |
| Admin reports | `/admin/reports` | System Administration only. |
| Resource Planning “Reports” tab | inside `/resource-planning` | In-page tab, not a sidebar report. |

## 2. Navigation today

Operations, not Engineering Operations, holds the reporting links:

- Finance → `/finance`
- Reports & Analytics → `/analytics` when the `reports_analytics` module is granted
- Engineering Reports → `/reports` when the `reports` module is granted and `reports_analytics` is not
- Predictive Intelligence → `/predictive` when `canViewReports`
- Management Cockpit → `/management` when `canViewReports`

`buildSectionNavItems` drops Engineering Reports when both modules are present. Admin and executives have both, so they already see one hub link plus Predictive and Management.

Engineering Operations does not list reports. IT Reports and Admin Reports stay in their own sections.

## 3. Routes and gates

- `/analytics` is `ModuleRoute` for `reports_analytics` only. A user with only `reports` cannot open the hub.
- `/reports` is `RoleRoute` with `canViewReports` (either report module, the view-reports special, read-only, or the Planning Board role).
- Catalog API allows Engineering items when either report module is granted. Finance items require `financial_planning`. HR items require `human_resources`.

## 4. Categories the catalog actually returns

- Engineering Reports
- Financial Reports
- HR Reports

Empty categories are not returned. There is no separate Customers or Workforce category. Customer and team reports are tabs on `/reports`.

## 5. APIs and calculations

The hub does not calculate reports. Engineering numbers stay in the reporting engine, timesheet services, and `ReportsPage` panels. Finance numbers stay in the finance services, including the Stage 1 currency handling. Exports stay on those panels (`xlsx` and `json` in `app/services/reporting/registry.py`, plus the existing panel export buttons). This stage will not call or change those services.

## 6. Permissions

No role default will be edited. The hub must keep using the catalog response, so a user does not see Finance or HR rows without those modules. Opening `/analytics` for a `reports`-only grant matches the catalog rule and does not add a module. IT, Admin, Predictive, and Management keep their current gates.

## 7. Exports

Export remains inside each report panel and is still gated by `canExportReports`. The hub does not export.

## 8. Overlap

Several Engineering catalog tiles open the same `/reports` URL. The page underneath already has distinct tabs. Predictive and Management are separate products, not duplicates of those tabs. IT and Admin reports belong to those modules.

## 9. Proposed consolidation

- One Operations entry, **Analytics**, path `/analytics`.
- Show it when the user has `reports_analytics` or `reports`.
- Remove the Engineering Reports sidebar item. Keep `/reports` and its tab query.
- Highlight Analytics while the path is `/analytics` or `/reports`.
- Keep Predictive, Management, Finance, HR, IT, and Admin navigation.
- Rebuild the hub as a compact category list. When the catalog includes Engineering Reports, list the nine existing tabs with their real `?tab=` links. Finance and HR rows stay the catalog links, including the future HR rows.
- Add an Analytics link on the engineering reports header so the open report can return to the hub.
- Do not change catalog JSON, report math, filters, or exports.

## 10. Risks

- A `reports`-only user can open the hub. The catalog still hides Finance and HR without those modules.
- A user with only the view-reports special can still open `/reports` and still has no sidebar report item. That matches today.
- Predictive and Management remain separate entries on purpose.

## 11. Default landing

`/analytics` is the landing page. It is a directory of existing reports, not a report itself. Engineering Performance stays the first tab when `/reports` is opened without a tab, which is existing behaviour.
