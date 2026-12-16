# Gate 37S ESLint remediation plan

Status: **plan only**. No frontend file was edited in this gate. No rule was disabled. The frontend was not reformatted.

## Reproduced result

Command: `npx eslint . -f json` in `frontend`, 16 Dec 2026.

| Result | Count |
| --- | --- |
| Errors | 155 |
| Warnings | 57 |
| Files | 110 |
| Exit code | 1 |

The earlier inventory was 156 errors before the donut immutability fix in `04109e5`. This run matches the expected 155.

| Rule | Severity | Count | Class |
| --- | --- | --- | --- |
| `react-hooks/set-state-in-effect` | error | 90 | React hooks and rendering |
| `react-refresh/only-export-components` | error | 36 | Maintainability |
| `react-hooks/refs` | error | 9 | React hooks and rendering |
| `@typescript-eslint/no-unused-vars` | error | 7 | Maintainability |
| `react-hooks/preserve-manual-memoization` | error | 7 | Runtime correctness |
| `no-useless-assignment` | error | 3 | Runtime correctness |
| `react-hooks/static-components` | error | 2 | React hooks and rendering |
| `preserve-caught-error` | error | 1 | Runtime correctness |
| `react-hooks/exhaustive-deps` | warning | 57 | Maintainability |
| `react-hooks/rules-of-hooks` | error | 0 | Already cleared in `8ae36cb` |
| `react-hooks/immutability` | error | 0 | Already cleared in `04109e5` |

No accessibility rule and no type-safety rule fired. `tsc` was not rerun in this gate.

Class totals: runtime correctness 11 errors, React hooks and rendering 101 errors, accessibility 0, type safety 0, maintainability 43 errors plus 57 warnings.

## Remediation groups

Run ESLint on the touched files after each group. Add or run the nearest existing test. Do not format the rest of the frontend. Do not add file-wide or global suppressions. Finance files in the working tree stay out of a lint-only edit unless the release owner includes them.

### Group A — already in HEAD

| Change | Evidence still required |
| --- | --- |
| `UserProfilePage.tsx` hooks order, commit `8ae36cb` | This run reports one remaining `set-state-in-effect` and no `rules-of-hooks`. |
| `DashboardCharts.tsx` donut, commit `04109e5` | This run does not report `react-hooks/immutability`. |

No further edit. A second person has not retested the profile page.

### Group B — runtime correctness, 11 errors

Fix these before the large effect cleanup. One file per change.

| File | Errors | Check |
| --- | --- | --- |
| `frontend/src/pages/admin/CustomersPage.tsx` | 4 `preserve-manual-memoization`, plus other classes | Customer directory still filters and pages. |
| `frontend/src/hooks/useAdminPermanentDelete.ts` | 2 `preserve-manual-memoization` | Delete confirmation still receives the current row. |
| `frontend/src/pages/admin/AdminSystemPage.tsx` | 1 `preserve-manual-memoization` | The memoized value still matches the current inputs. |
| `frontend/src/components/timesheets/TimesheetEntriesTable.tsx` | 1 `no-useless-assignment`, plus 1 unused | Entry rows still render the intended hours. |
| `frontend/src/pages/it/ITMasterDataPage.tsx` | 1 `no-useless-assignment` | The assigned value is the one the screen uses. |
| `frontend/src/utils/financeWhatIf.ts` | 1 `no-useless-assignment` | Existing finance what-if tests, without changing finance totals. |
| `frontend/e2e/helpers/auth.ts` | 1 `preserve-caught-error` | Keep the original error attached if the helper rethrows. Do not run Playwright against a shared database. |

### Group C — shared hooks and session state

These can reset state or read a ref during render. Fix one file, then lint that file.

| Order | File | Why this order |
| --- | --- | --- |
| 1 | `frontend/src/hooks/usePagination.ts` | Shared by many lists. 2 refs, 2 effects. |
| 2 | `frontend/src/hooks/useDirtyForm.ts` | Shared unsaved-change guard. |
| 3 | `frontend/src/context/AuthContext.tsx` | Session state. |
| 4 | `frontend/src/pages/PlanningBoardPage.tsx` | One effect and one fast-refresh export. Do not change the hours label. |
| 5 | `frontend/src/components/projects/ProjectFormDialog.tsx` | Six effects and one ref. |
| 6 | `frontend/src/pages/ProjectsPage.tsx` | Four effects and seven dependency warnings. |

Test pagination, a dirty form, login, and opening a planning-board card after each related edit.

### Group D — components created during render

| File | Error |
| --- | --- |
| `frontend/src/components/projects/command-center/ProjectWorkstreamSection.tsx` | `static-components` |
| `frontend/src/components/resource-planning/ResourcePlanningDataQualityPanel.tsx` | `static-components` |

Move the component out of the render path. Confirm the section still mounts once.

### Group E — fast refresh exports

36 `react-refresh/only-export-components` errors. Production rendering does not depend on them. Move constants and helpers into a sibling module, one directory at a time. `FinanceTeamFilter.tsx` has 8. Leave finance behavior unchanged. Highest remaining clusters are `TimesheetMonthGrid.tsx` (6), `ExecutiveKpiGrid.tsx` (3), and `PreferencesContext.tsx` (3).

### Group F — dependency warnings

57 `exhaustive-deps` warnings. Review the dependency list. Do not add every suggested dependency in one pass. Start with `ProjectsPage.tsx` (7) and `useTimesheetMonthWorkspace.ts` (5). Re-lint the file and click through the screen.

### Group G — unused names

Seven `no-unused-vars` errors, in `CustomersPage.tsx` (2), `TimesheetEntryForm.tsx` (2), `ProjectWorkstreamSection.tsx` (1), `TimesheetEntriesTable.tsx` (1), and `adminNavigation.ts` (1). Remove or use the name after the behavior in that file is confirmed.

### Remaining effect errors

After Groups B through D, about 90 `set-state-in-effect` errors remain across admin settings pages, IT pages, finance panels, and timesheets. Take them in batches of one page. Many are form-reset effects. Each batch needs a lint run and a save or cancel check on that page. Do not rewrite all 90 in one change.

Residual debt is not accepted. QA-003 stays open until ESLint exits 0 or the release owner accepts a named remainder.

## File inventory

The table lists every file from this run. Counts are errors, then warnings.

| Errors | Warnings | Class | File | Rules |
| --- | --- | --- | --- | --- |
| 10 | 0 | Runtime correctness | `frontend/src/pages/admin/CustomersPage.tsx` | react-hooks/preserve-manual-memoization 4, react-hooks/set-state-in-effect 3, @typescript-eslint/no-unused-vars 2, react-hooks/refs 1 |
| 8 | 0 | Maintainability | `frontend/src/components/finance/FinanceTeamFilter.tsx` | react-refresh/only-export-components 8 |
| 7 | 0 | React hooks and rendering | `frontend/src/components/projects/ProjectFormDialog.tsx` | react-hooks/set-state-in-effect 6, react-hooks/refs 1 |
| 6 | 0 | Maintainability | `frontend/src/components/timesheets/TimesheetMonthGrid.tsx` | react-refresh/only-export-components 6 |
| 5 | 1 | React hooks and rendering | `frontend/src/pages/admin/ProjectTemplateEditorPage.tsx` | react-hooks/set-state-in-effect 4, react-hooks/exhaustive-deps 1, react-hooks/refs 1 |
| 5 | 0 | React hooks and rendering | `frontend/src/pages/it/ITAssetsPage.tsx` | react-hooks/set-state-in-effect 5 |
| 4 | 1 | Maintainability | `frontend/src/components/timesheets/TimesheetEntryForm.tsx` | @typescript-eslint/no-unused-vars 2, react-hooks/set-state-in-effect 2, react-hooks/exhaustive-deps 1 |
| 4 | 0 | React hooks and rendering | `frontend/src/hooks/usePagination.ts` | react-hooks/refs 2, react-hooks/set-state-in-effect 2 |
| 4 | 7 | React hooks and rendering | `frontend/src/pages/ProjectsPage.tsx` | react-hooks/exhaustive-deps 7, react-hooks/set-state-in-effect 4 |
| 3 | 0 | Maintainability | `frontend/src/components/dashboard/ExecutiveKpiGrid.tsx` | react-refresh/only-export-components 3 |
| 3 | 0 | Maintainability | `frontend/src/components/projects/command-center/ProjectWorkstreamSection.tsx` | @typescript-eslint/no-unused-vars 1, react-hooks/set-state-in-effect 1, react-hooks/static-components 1 |
| 3 | 0 | Maintainability | `frontend/src/context/PreferencesContext.tsx` | react-refresh/only-export-components 3 |
| 2 | 0 | Maintainability | `frontend/src/components/finance/FinanceCockpitPrimitives.tsx` | react-refresh/only-export-components 2 |
| 2 | 2 | React hooks and rendering | `frontend/src/components/finance/FinanceTeamCommercialPanel.tsx` | react-hooks/set-state-in-effect 2, react-hooks/exhaustive-deps 2 |
| 2 | 0 | React hooks and rendering | `frontend/src/components/layout/AppSidebar.tsx` | react-hooks/set-state-in-effect 2 |
| 2 | 1 | React hooks and rendering | `frontend/src/components/performance/TeamSkillMatrixPanel.tsx` | react-hooks/set-state-in-effect 2, react-hooks/exhaustive-deps 1 |
| 2 | 0 | React hooks and rendering | `frontend/src/components/resource-planning/ResourcePackageAssignDialog.tsx` | react-hooks/set-state-in-effect 2 |
| 2 | 0 | Maintainability | `frontend/src/components/timesheets/TimesheetEntriesTable.tsx` | @typescript-eslint/no-unused-vars 1, no-useless-assignment 1 |
| 2 | 0 | React hooks and rendering | `frontend/src/context/AuthContext.tsx` | react-hooks/set-state-in-effect 1, react-refresh/only-export-components 1 |
| 2 | 0 | Runtime correctness | `frontend/src/hooks/useAdminPermanentDelete.ts` | react-hooks/preserve-manual-memoization 2 |
| 2 | 0 | React hooks and rendering | `frontend/src/hooks/useDirtyForm.ts` | react-hooks/set-state-in-effect 1, react-hooks/refs 1 |
| 2 | 0 | Maintainability | `frontend/src/pages/FinanceDashboardPage.tsx` | react-refresh/only-export-components 1, react-hooks/set-state-in-effect 1 |
| 2 | 0 | React hooks and rendering | `frontend/src/pages/OnboardingPage.tsx` | react-hooks/set-state-in-effect 2 |
| 2 | 0 | Maintainability | `frontend/src/pages/PlanningBoardPage.tsx` | react-refresh/only-export-components 1, react-hooks/set-state-in-effect 1 |
| 2 | 0 | React hooks and rendering | `frontend/src/pages/TimesheetEntryPage.tsx` | react-hooks/set-state-in-effect 2 |
| 2 | 0 | React hooks and rendering | `frontend/src/pages/admin/CompanyProfilePage.tsx` | react-hooks/set-state-in-effect 1, react-hooks/refs 1 |
| 2 | 0 | React hooks and rendering | `frontend/src/pages/admin/ContactsPage.tsx` | react-hooks/set-state-in-effect 2 |
| 1 | 0 | Runtime correctness | `frontend/e2e/helpers/auth.ts` | preserve-caught-error 1 |
| 1 | 0 | Maintainability | `frontend/src/components/admin/UserAccessControlSection.tsx` | react-refresh/only-export-components 1 |
| 1 | 0 | Maintainability | `frontend/src/components/analytics/DashboardWidgetToolbar.tsx` | react-refresh/only-export-components 1 |
| 1 | 0 | React hooks and rendering | `frontend/src/components/branding/CompanyLogo.tsx` | react-hooks/set-state-in-effect 1 |
| 1 | 0 | Maintainability | `frontend/src/components/common/GlobalDragAutoScroll.tsx` | react-refresh/only-export-components 1 |
| 1 | 0 | React hooks and rendering | `frontend/src/components/common/ProTrackPagination.tsx` | react-hooks/set-state-in-effect 1 |
| 1 | 0 | React hooks and rendering | `frontend/src/components/customers/CustomerSalesSection.tsx` | react-hooks/set-state-in-effect 1 |
| 1 | 0 | React hooks and rendering | `frontend/src/components/customers/SalesAccountWork.tsx` | react-hooks/set-state-in-effect 1 |
| 1 | 0 | Maintainability | `frontend/src/components/dashboard/OperationalKpiGrid.tsx` | react-refresh/only-export-components 1 |
| 1 | 0 | Maintainability | `frontend/src/components/finance/AnnualPlanPanel.tsx` | react-refresh/only-export-components 1 |
| 1 | 2 | React hooks and rendering | `frontend/src/components/finance/FinanceExpensesPanel.tsx` | react-hooks/exhaustive-deps 2, react-hooks/set-state-in-effect 1 |
| 1 | 1 | React hooks and rendering | `frontend/src/components/finance/FinanceOverheadsPanel.tsx` | react-hooks/exhaustive-deps 1, react-hooks/set-state-in-effect 1 |
| 1 | 0 | React hooks and rendering | `frontend/src/components/finance/FinanceOverviewPanel.tsx` | react-hooks/set-state-in-effect 1 |
| 1 | 1 | React hooks and rendering | `frontend/src/components/finance/FinanceQuotesPanel.tsx` | react-hooks/set-state-in-effect 1, react-hooks/exhaustive-deps 1 |
| 1 | 0 | React hooks and rendering | `frontend/src/components/finance/FinanceScenariosPanel.tsx` | react-hooks/set-state-in-effect 1 |
| 1 | 0 | React hooks and rendering | `frontend/src/components/finance/InvoicePdfImportDialog.tsx` | react-hooks/set-state-in-effect 1 |
| 1 | 0 | React hooks and rendering | `frontend/src/components/finance/QuotePaymentSchedulePanel.tsx` | react-hooks/set-state-in-effect 1 |
| 1 | 0 | React hooks and rendering | `frontend/src/components/finance/QuotePdfImportDialog.tsx` | react-hooks/set-state-in-effect 1 |
| 1 | 0 | Maintainability | `frontend/src/components/layout/AdminBreadcrumbs.tsx` | react-refresh/only-export-components 1 |
| 1 | 0 | Maintainability | `frontend/src/components/layout/AppBreadcrumbs.tsx` | react-refresh/only-export-components 1 |
| 1 | 0 | React hooks and rendering | `frontend/src/components/planningBoard/RoomTeamsDialog.tsx` | react-hooks/set-state-in-effect 1 |
| 1 | 0 | React hooks and rendering | `frontend/src/components/projects/MilestoneFormDialog.tsx` | react-hooks/set-state-in-effect 1 |
| 1 | 0 | Maintainability | `frontend/src/components/projects/ProjectTable.tsx` | react-refresh/only-export-components 1 |
| 1 | 0 | React hooks and rendering | `frontend/src/components/projects/workspace/ProjectMilestoneGridRow.tsx` | react-hooks/set-state-in-effect 1 |
| 1 | 2 | React hooks and rendering | `frontend/src/components/reports/DesignerTeamTimesheetPanel.tsx` | react-hooks/exhaustive-deps 2, react-hooks/set-state-in-effect 1 |
| 1 | 0 | Maintainability | `frontend/src/components/reports/ReportPeriodSelectors.tsx` | react-refresh/only-export-components 1 |
| 1 | 0 | React hooks and rendering | `frontend/src/components/resource-planning/ResourcePlanningDataQualityPanel.tsx` | react-hooks/static-components 1 |
| 1 | 0 | Maintainability | `frontend/src/config/adminNavigation.ts` | @typescript-eslint/no-unused-vars 1 |
| 1 | 0 | Maintainability | `frontend/src/context/CompanyContext.tsx` | react-refresh/only-export-components 1 |
| 1 | 0 | Maintainability | `frontend/src/context/ToastContext.tsx` | react-refresh/only-export-components 1 |
| 1 | 0 | React hooks and rendering | `frontend/src/hooks/useGeneratedReportQuery.ts` | react-hooks/set-state-in-effect 1 |
| 1 | 0 | React hooks and rendering | `frontend/src/hooks/useNavigationBlocker.ts` | react-hooks/refs 1 |
| 1 | 0 | React hooks and rendering | `frontend/src/hooks/useOpenCreateFromQuery.ts` | react-hooks/refs 1 |
| 1 | 0 | React hooks and rendering | `frontend/src/hooks/useResponsiveShell.ts` | react-hooks/set-state-in-effect 1 |
| 1 | 1 | React hooks and rendering | `frontend/src/pages/ExitProcessPage.tsx` | react-hooks/exhaustive-deps 1, react-hooks/set-state-in-effect 1 |
| 1 | 0 | React hooks and rendering | `frontend/src/pages/LoginPage.tsx` | react-hooks/set-state-in-effect 1 |
| 1 | 0 | React hooks and rendering | `frontend/src/pages/ReportsPage.tsx` | react-hooks/set-state-in-effect 1 |
| 1 | 0 | React hooks and rendering | `frontend/src/pages/SsoCallbackPage.tsx` | react-hooks/set-state-in-effect 1 |
| 1 | 0 | React hooks and rendering | `frontend/src/pages/TimesheetMonthPage.tsx` | react-hooks/set-state-in-effect 1 |
| 1 | 3 | React hooks and rendering | `frontend/src/pages/TimesheetsPage.tsx` | react-hooks/exhaustive-deps 3, react-hooks/set-state-in-effect 1 |
| 1 | 0 | React hooks and rendering | `frontend/src/pages/UserProfilePage.tsx` | react-hooks/set-state-in-effect 1 |
| 1 | 0 | Runtime correctness | `frontend/src/pages/admin/AdminSystemPage.tsx` | react-hooks/preserve-manual-memoization 1 |
| 1 | 0 | React hooks and rendering | `frontend/src/pages/admin/BrandingPage.tsx` | react-hooks/set-state-in-effect 1 |
| 1 | 0 | React hooks and rendering | `frontend/src/pages/admin/CommercialSettingsPage.tsx` | react-hooks/set-state-in-effect 1 |
| 1 | 0 | React hooks and rendering | `frontend/src/pages/admin/EmailSettingsPage.tsx` | react-hooks/set-state-in-effect 1 |
| 1 | 1 | React hooks and rendering | `frontend/src/pages/admin/EmailTemplatesPage.tsx` | react-hooks/set-state-in-effect 1, react-hooks/exhaustive-deps 1 |
| 1 | 0 | React hooks and rendering | `frontend/src/pages/admin/FilePathSettingsPage.tsx` | react-hooks/set-state-in-effect 1 |
| 1 | 1 | React hooks and rendering | `frontend/src/pages/admin/NonProductiveCodesPage.tsx` | react-hooks/set-state-in-effect 1, react-hooks/exhaustive-deps 1 |
| 1 | 1 | React hooks and rendering | `frontend/src/pages/admin/NotificationSettingsPage.tsx` | react-hooks/set-state-in-effect 1, react-hooks/exhaustive-deps 1 |
| 1 | 0 | React hooks and rendering | `frontend/src/pages/admin/ProjectTypesPage.tsx` | react-hooks/set-state-in-effect 1 |
| 1 | 0 | React hooks and rendering | `frontend/src/pages/admin/RolesPage.tsx` | react-hooks/set-state-in-effect 1 |
| 1 | 0 | React hooks and rendering | `frontend/src/pages/admin/SalesPipelinePage.tsx` | react-hooks/set-state-in-effect 1 |
| 1 | 0 | React hooks and rendering | `frontend/src/pages/admin/SecurityCenterPage.tsx` | react-hooks/set-state-in-effect 1 |
| 1 | 0 | React hooks and rendering | `frontend/src/pages/admin/StreamsPage.tsx` | react-hooks/set-state-in-effect 1 |
| 1 | 0 | React hooks and rendering | `frontend/src/pages/admin/TaskTypesPage.tsx` | react-hooks/set-state-in-effect 1 |
| 1 | 0 | React hooks and rendering | `frontend/src/pages/admin/TeamsPage.tsx` | react-hooks/set-state-in-effect 1 |
| 1 | 0 | React hooks and rendering | `frontend/src/pages/admin/UsersPage.tsx` | react-hooks/set-state-in-effect 1 |
| 1 | 0 | React hooks and rendering | `frontend/src/pages/admin/WorkingModelsPage.tsx` | react-hooks/set-state-in-effect 1 |
| 1 | 0 | React hooks and rendering | `frontend/src/pages/admin/WorkstreamsPage.tsx` | react-hooks/set-state-in-effect 1 |
| 1 | 0 | React hooks and rendering | `frontend/src/pages/it/ITComputersPage.tsx` | react-hooks/set-state-in-effect 1 |
| 1 | 0 | Runtime correctness | `frontend/src/pages/it/ITMasterDataPage.tsx` | no-useless-assignment 1 |
| 1 | 0 | React hooks and rendering | `frontend/src/pages/it/ITSettingsPage.tsx` | react-hooks/set-state-in-effect 1 |
| 1 | 0 | Runtime correctness | `frontend/src/utils/financeWhatIf.ts` | no-useless-assignment 1 |
| 0 | 1 | Maintainability | `frontend/src/components/common/ClientPaginatedDataGrid.tsx` | react-hooks/exhaustive-deps 1 |
| 0 | 2 | Maintainability | `frontend/src/components/finance/FinancePeopleCostsPanel.tsx` | react-hooks/exhaustive-deps 2 |
| 0 | 2 | Maintainability | `frontend/src/components/performance/CompensationApprovalsPanel.tsx` | react-hooks/exhaustive-deps 2 |
| 0 | 1 | Maintainability | `frontend/src/components/performance/PerformanceTemplatesCyclesPanel.tsx` | react-hooks/exhaustive-deps 1 |
| 0 | 1 | Maintainability | `frontend/src/components/reports/ReportAnalyticsViews.tsx` | react-hooks/exhaustive-deps 1 |
| 0 | 1 | Maintainability | `frontend/src/components/resource-planning/ResourcePlanningTimeline.tsx` | react-hooks/exhaustive-deps 1 |
| 0 | 1 | Maintainability | `frontend/src/context/AppThemeProvider.tsx` | react-hooks/exhaustive-deps 1 |
| 0 | 1 | Maintainability | `frontend/src/hooks/useClientPagination.ts` | react-hooks/exhaustive-deps 1 |
| 0 | 2 | Maintainability | `frontend/src/hooks/usePaginatedQuery.ts` | react-hooks/exhaustive-deps 2 |
| 0 | 5 | Maintainability | `frontend/src/hooks/useTimesheetMonthWorkspace.ts` | react-hooks/exhaustive-deps 5 |
| 0 | 1 | Maintainability | `frontend/src/pages/AnalyticsHubPage.tsx` | react-hooks/exhaustive-deps 1 |
| 0 | 3 | Maintainability | `frontend/src/pages/HistoricalImportPage.tsx` | react-hooks/exhaustive-deps 3 |
| 0 | 2 | Maintainability | `frontend/src/pages/PastEmployeesPage.tsx` | react-hooks/exhaustive-deps 2 |
| 0 | 2 | Maintainability | `frontend/src/pages/PerformanceReviewListingPage.tsx` | react-hooks/exhaustive-deps 2 |
| 0 | 1 | Maintainability | `frontend/src/pages/PerformanceReviewWorkspacePage.tsx` | react-hooks/exhaustive-deps 1 |
| 0 | 1 | Maintainability | `frontend/src/pages/TrainingPage.tsx` | react-hooks/exhaustive-deps 1 |
| 0 | 1 | Maintainability | `frontend/src/pages/admin/OrgDepartmentsPage.tsx` | react-hooks/exhaustive-deps 1 |
| 0 | 1 | Maintainability | `frontend/src/pages/admin/ProjectTemplatesPage.tsx` | react-hooks/exhaustive-deps 1 |
| 0 | 2 | Maintainability | `frontend/src/pages/admin/RoleHierarchyPage.tsx` | react-hooks/exhaustive-deps 2 |
| 0 | 1 | Maintainability | `frontend/src/pages/admin/SalesPortfolioPage.tsx` | react-hooks/exhaustive-deps 1 |

Inventory rows: 110.
