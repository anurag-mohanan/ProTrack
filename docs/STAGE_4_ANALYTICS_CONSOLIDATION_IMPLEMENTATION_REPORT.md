# Stage 4 analytics consolidation implementation report

Date: 1 December 2026. Developer environment only. Production was not opened.

Status: **PARTIAL**

## 1. Summary

Operations now has one **Analytics** entry at `/analytics`. The separate Engineering Reports sidebar item is gone. `/reports` and its tab URLs still open the same report page. The hub lists the nine engineering tabs, the existing Finance links, and the existing HR links, including the two future HR rows. Report calculations, catalog JSON, exports, and permission rules were not changed.

## 2. Pre-implementation audit

`docs/STAGE_4_PRE_IMPLEMENTATION_AUDIT.md`. Reporting already lived in Operations as “Reports & Analytics” plus a conditional “Engineering Reports” item. The hub called `GET /api/v1/analytics/catalog`. Several engineering tiles opened the same `/reports` URL. Predictive Intelligence, Management Cockpit, IT Reports, and Admin Reports are separate workspaces and were left in place.

## 3. Navigation changes

| Before | After |
| --- | --- |
| Reports & Analytics → `/analytics` | Analytics → `/analytics` |
| Engineering Reports → `/reports`, hidden when both report modules exist | Removed from the sidebar |
| Predictive Intelligence, Management Cockpit | Unchanged |
| Finance, HR, IT Reports, Admin Reports | Unchanged |

Analytics stays highlighted on `/analytics` and `/reports`. A user with `reports_analytics` or `reports` sees the entry. The hub route allows either module, which matches the catalog. It does not use the view-reports special, so that special does not gain the hub.

In the developer admin browser, Operations showed Finance, Analytics, Predictive Intelligence, and Management Cockpit. Engineering Operations did not gain a second reports link. IT still has its own Reports item.

## 4. Report categories

Shown only when the catalog returns them:

- **Engineering Reports** — Engineering Performance, Quote-to-Delivery, Control Tower, Forecasts, Timesheet Reports, Operational Overview, Project Hours, Team Reports, Customer Timesheet Pack. Each link uses the existing `?tab=` slug.
- **Financial Reports** — Profit & Loss, Project Profitability, Budget vs Actual, Revenue Trend, AI Insights. Same Finance paths as the catalog.
- **HR Reports** — Team Productivity, Timesheet Completion, plus Leave and Attendance marked not available yet.

The category switcher is All, Engineering, Financial, HR. Search filters the rows in the browser.

## 5. Route compatibility

| URL | Result |
| --- | --- |
| `/analytics` | Hub |
| `/reports?tab=engineering-performance` | Engineering Performance tab selected. Analytics link returned to the hub. Sidebar Analytics stayed active. |
| `/reports?tab=timesheet-reports` | Timesheet Reports tab selected. Download Excel was visible and was not clicked. |

Direct `/reports` without a tab still uses the existing first tab.

## 6. Permission validation

- `test_analytics_catalog_admin`: passed. Financial and HR categories are present for admin.
- `test_analytics_catalog_designer_empty_or_forbidden`: passed. The designer catalog is empty.
- A restricted user was not signed in. The known test password was not retried after the Stage 3.1 401 results. No user or permission was edited.

## 7. Functional validation

Admin browser:

- Hub search for “Profit” left Profit & Loss and Project Profitability.
- Engineering Performance opened from the hub.
- Report filters control was present on the report page.
- Timesheet report showed Download Excel. The file was not generated.
- Future Leave and Attendance rows are visible and are not links.

## 8. Regression testing

- `npx tsc -b` in `frontend`: exit 0.
- The two analytics catalog tests: **2 passed** (6.06s).
- No report service, finance service, or export code was edited.
- No Playwright spec covers this hub. The resource-planning spec was not re-run.

## 9. UI validation

| Viewport | Page scroll width | Category control |
| --- | --- | --- |
| 1280×800 | 1280 on the hub; 1265 on the open report | HR button ended at x=527 |
| 1440×900 | 1440 on the hub | HR button ended at x=527 |

No horizontal overflow. The switcher and report list stayed inside the viewport.

## 10. Code and data changes

- `frontend/src/utils/permissions.ts`
- `frontend/src/components/layout/AppSidebar.tsx`
- `frontend/src/components/layout/AppBreadcrumbs.tsx`
- `frontend/src/routes/AnalyticsRoute.tsx`
- `frontend/src/App.tsx`
- `frontend/src/pages/AnalyticsHubPage.tsx`
- `frontend/src/pages/ReportsPage.tsx`
- `docs/STAGE_4_PRE_IMPLEMENTATION_AUDIT.md`
- `docs/STAGE_4_ANALYTICS_CONSOLIDATION_IMPLEMENTATION_REPORT.md`

No migration. No database rows were edited. The catalog API was not changed.

## 11. Environment

Local Vite `http://localhost:5173` and API `http://127.0.0.1:8000`, developer admin. Production was not used.

## 12. Limitations

- Restricted-role use of the hub was not signed in. Designer catalog emptiness is covered by the API test only.
- Download Excel was seen and not executed.
- Predictive Intelligence and Management Cockpit remain separate Operations entries because they are not engineering report tabs.
- IT Reports and Admin Reports stay in those sections.

## 13. Final status

**PARTIAL**

The admin Analytics workspace, legacy report routes, category search, and both desktop widths were checked. A restricted browser session and a real export download were not completed, so this is not a full pass. Stage 5 was not started.
