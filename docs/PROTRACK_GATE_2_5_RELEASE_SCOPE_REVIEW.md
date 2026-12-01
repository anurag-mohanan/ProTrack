# ProTrack Gate 2.5 — Release scope review

Date: 1 December 2026. This is an owner-review packet. It does not approve a commit, a release branch, or a tag. Gate 3 stays blocked.

Superseded for repository state by `docs/PROSOHM_GATE_2_6_SCOPE_VERIFICATION.md`. After this report was written, HEAD moved to `2ec0c5d` in a commit this gate did not create. The inventory below describes the tree at `c7aafad`.

## 1. Executive summary

The working tree was inventoried in full. There are 67 modified tracked paths and 18 untracked paths. There are no deletions and no renames. Nothing was reset, cleaned, stashed, or committed.

The branch already contains 14 commits that are not on the remote. Those commits are a large sales, tenant, currency, and cutover programme. They are part of HEAD. They cannot be removed from a release of this branch without rewriting history, which this gate does not propose.

The uncommitted work splits into four decisions for the owner:

1. Include the Gate 2.1–2.3 test-safety and regression fixes. Evidence exists.
2. Include the usability navigation and shared-header work only if the owner accepts a partial UI stage.
3. Include the uncommitted finance and customer-delete behaviour only after review. It changes what inactive customers and unlocked currencies do.
4. Exclude generated files, the bytecode cache, and the FreeFileSync database.

A single release hash does not exist until those decisions are made and someone commits. This document does not do that.

## 2. Gate 2.5 verdict

**PASS** for the review packet.

PASS does not authorize a commit. No owner decision in section 12 has been recorded. Every row is still waiting.

## 3. Branch, HEAD, and upstream

| Item | Value |
|---|---|
| Branch | `rca/shared-regression-recovery` |
| HEAD | `c7aafad77d924d17b07ed03570ace05ca7f404cd` |
| Upstream | `origin/rca/shared-regression-recovery` |
| Ahead / behind | 14 / 0 |
| `PROTRACK_PHASE4` | Left unchanged. Last confirmed value in this programme was `1`. |

HEAD message: “Enhance Currency Conversion and Reporting Features”.

The 14 commits, newest first, are already in history:

| Commit | Subject |
|---|---|
| `c7aafad` | Enhance Currency Conversion and Reporting Features |
| `dd570ad` | Enhance Sales Activity Tracking and UI Improvements |
| `a3c42d6` | Enhance Sales Navigation and Permissions |
| `b4077d8` | Refactor Stack Properties in Sales Account Contacts and Sales Contacts Page |
| `d696b05` | Enhance Sales Activity Management and UI Components |
| `30cf314` | Add Sales Contact Management Features and Update Access Control |
| `db56e21` | Add Sales Account Source and Enhance Sales Profile Management |
| `fdfc364` | Enhance Authentication and API Structure |
| `c0995da` | Update Tenant Binding Logic and Enhance RLS Management |
| `6346212` | Add Active Tenant Function for Policy Management |
| `ac7503f` | Enhance UI Components and Project Management Features |
| `d8e4253` | Enhance Tenant Context Management and Error Handling |
| `3f427e7` | Add Sales Profile Management Features and Update Access Control |
| `ce3a660` | Enhance Reporting and Permissions Functionality |

`git diff --stat origin/rca/shared-regression-recovery...HEAD` reports 291 files, about 30,982 insertions and 901 deletions. That range adds Alembic `001` through `006`, PostgreSQL RLS and tenant binding, the sales module and its import tools, currency conversion, cutover review, project workspace work already committed, and many phase scripts. It also committed `app/__pycache__` bytecode, `sync.ffs_db`, `data/health_history.json`, and `docs/IT_IMPORT_RESULT.md`. Those four should not have been in a release commit. They are already in history. Do not rewrite them in this gate. Do not add the new bytes of those files.

## 4. Working-tree status

`git status --porcelain` shows only `M` and `??`. No `D`, no `R`.

`git diff --stat` for the unstaged tracked work: 67 files, 725 insertions, 596 deletions. Two paths are binary (`router_factory.cpython-313.pyc`, `sync.ffs_db`).

Line-ending warnings appeared for `frontend/src/App.tsx`, `OnboardingPage.tsx`, and `ReportsPage.tsx` (LF will be stored as CRLF if Git touches them). That is not a content decision.

## 5. Complete change inventory

Category key: **A** candidate, **B** candidate that needs review, **C** out of scope, **D** generated or local, **E** sensitive, **F** unresolved. No path was left in F. No path is C solely because it is uncommitted; C is used only when the file is not part of the product change set.

### Modified tracked files

| Path | Class | What changed |
|---|---|---|
| `.env.example` | A | Documents PostgreSQL-for-production and the secret names. Placeholders only. |
| `frontend/.env.example` | A | RC5 labels. No secret value. |
| `frontend/.env.production.example` | A | Same label alignment. |
| `deploy/README.md` | A | SQLite versus PostgreSQL startup. Gate 2.4 corrected the greenfield steps so they match `schema_guard.py`. |
| `app/api/v1/settings.py` | A | Public settings read company data inside the deployment tenant. Gate 2.2. |
| `app/api/v1/system.py` | A | Security-policy payload reports `is_internal_release()` instead of a hardcoded true. |
| `app/services/finance/quote_import_service.py` | A | Clearing `is_invoiced` deletes only the synthetic legacy invoice line. Gate 2.2. |
| `app/schemas/historical_timesheet_import.py` | A | `ignore_duplicate_check` defaults to false. Gate 2.3. |
| `app/services/historical_timesheet_import_service.py` | A | Same default in the import context and saved resolutions. |
| `app/services/it_asset_service.py` | A | Import may keep a model string when make is absent. |
| `app/services/it_data_import_service.py` | A | Commit passes that flag. |
| `app/services/it_master_data_service.py` | A | Interactive create still requires a make. |
| `tests/pg_phase4_support.py` | A | Lab migration requires `PROTRACK_PHASE4=migrate-lab`, loopback, and an allowlisted database name. |
| `tests/test_phase4_lab_guard.py` | A | Untracked. Proves the guard does not connect. Listed with untracked files below. |
| `tests/test_pg_phase4_workflow.py` | A | Skip unless the lab flag is exact. |
| `tests/test_pg_rls_matrix.py` | A | Same. |
| `tests/test_pg_rls_runtime.py` | A | Same. |
| `tests/test_pg_rls_coverage.py` | A | Same. |
| `tests/test_pg_tenant_context.py` | A | Same. |
| `tests/test_sqlite_pg_loader.py` | A | Refuses a non-loopback lab target before connect. |
| `tests/test_connected_protrack_wave45.py` | A | OCR test uses the current extractor. |
| `tests/test_finance_quote_pdf_import.py` | A | Patches `extract_raw_document_text`. |
| `tests/test_finance_wave1_closeout.py` | A | PDF mock retargeted. Receivables fixtures send due date and invoice number. |
| `tests/test_prosohm_quote_pdf_import.py` | A | Golden date is ISO `2026-04-10`. Day-first checks added. |
| `tests/test_fixed_resource_overhead.py` | A | Gross profit expectation matches month awards, not pipeline. |
| `tests/test_historical_timesheet_import.py` | A | Skip assertion kept. Failure message includes the summary. |
| `tests/test_shift_aware_allocation.py` | A | Race threads copy context vars. |
| `app/services/finance/dashboard_service.py` | B | Adds `totals_status` / `incomplete_reason` when a quote has no locked rate. Two lines. |
| `app/services/finance/fy_turnover_service.py` | B | Missing rate returns null INR amounts instead of zero, and the control total skips those nulls. |
| `app/services/finance/receivables_service.py` | B | Same incomplete-total fields on the aging payload. |
| `app/services/management/business.py` | B | Cockpit INR totals omit quotes with no locked rate and say how many were omitted. |
| `app/api/v1/router_factory.py` | B | Customer and other CRUD deletes turn an `IntegrityError` into HTTP 409 and tell the caller to archive. |
| `app/crud/customer.py` | B | Customer list hides inactive rows unless `include_inactive` or `is_active` is set. |
| `app/services/master_data_delete_service.py` | B | Customer delete checks add end-customer projects, child customers, sales profiles, contacts, activities, and notes. |
| `app/services/sales_allocation_service.py` | B | Portfolio lists active customers only. |
| `frontend/src/App.tsx` | B | Mounts `AnalyticsRoute` around the analytics page. |
| `frontend/src/routes/AnalyticsRoute.tsx` | B | Untracked. Required by `App.tsx`. |
| `frontend/src/pages/AnalyticsHubPage.tsx` | B | Large reduction (about 590 lines in the diff stat). Hub becomes a switch into existing report surfaces. Stage 4. |
| `frontend/src/pages/ReportsPage.tsx` | B | Small header or route alignment with the hub. |
| `frontend/src/utils/permissions.ts` | B | Sidebar: one Analytics entry, one HR entry. Child HR routes stay reachable through `activePaths`. |
| `frontend/src/components/layout/AppSidebar.tsx` | B | Nav consumes that collapse. |
| `frontend/src/components/layout/AdminSidebar.tsx` | B | Admin nav alignment. |
| `frontend/src/components/layout/AppBreadcrumbs.tsx` | B | Breadcrumb labels for the collapsed sections. |
| `frontend/src/components/hr/HrWorkspaceHeader.tsx` | B | Untracked shared HR header. |
| `frontend/src/components/sales/SalesWorkspaceHeader.tsx` | B | Untracked shared sales header. |
| `frontend/src/pages/HrDashboardPage.tsx` | B | Uses the shared header. |
| `frontend/src/pages/OnboardingPage.tsx` | B | Same. |
| `frontend/src/pages/TrainingPage.tsx` | B | Same. |
| `frontend/src/pages/ExitProcessPage.tsx` | B | Same. |
| `frontend/src/pages/PastEmployeesPage.tsx` | B | Same. |
| `frontend/src/pages/HrProcessAuditPage.tsx` | B | Same. |
| `frontend/src/pages/admin/CustomersPage.tsx` | B | Header alignment. Customer chrome was not folded into Sales. |
| `frontend/src/pages/admin/SalesContactsPage.tsx` | B | Shared sales header. |
| `frontend/src/pages/admin/SalesPortfolioPage.tsx` | B | Same. |
| `frontend/src/pages/admin/SalesWorkQueuePage.tsx` | B | Same. |
| `frontend/src/pages/EngineeringCalendarPage.tsx` | B | Shared header. |
| `frontend/src/components/common/PageHeader.tsx` | B | Shared header behaviour from Stage 6. |
| `frontend/src/components/ui/design-system/ModernPageHeader.tsx` | B | Same. |
| `frontend/src/components/workforce/WorkforceViewSwitch.tsx` | B | Workforce view switch. |
| `frontend/src/components/projects/ProjectWorkspaceViewSwitch.tsx` | B | Untracked. Project workspace switch. |
| `frontend/src/components/projects/ProjectTable.tsx` | B | Header or density alignment. |
| `frontend/src/components/projects/command-center/ProjectBoardList.tsx` | B | Shows part description and milestone counts. |
| `frontend/src/types/Ai.ts` | B | `WallProjectCard` gains `part_description`, `completed_milestones`, `total_milestones`. |
| `tests/test_planning_board.py` | B | Asserts those three fields and `completed <= total`. |
| `frontend/e2e/resource-planning.spec.ts` | B | Expects the Workforce heading and the Resource Planning view button. Playwright was not run. |
| `frontend/src/components/finance/FinanceFyTurnoverSection.tsx` | B | UI for incomplete FY totals. |
| `frontend/src/components/finance/FinanceOverviewPanel.tsx` | B | UI for incomplete overview totals. |
| `frontend/src/components/finance/FinanceQuotesPanel.tsx` | B | Small quote-panel alignment. |
| `app/api/v1/__pycache__/router_factory.cpython-313.pyc` | D | Bytecode. Already tracked. The new bytes match the router change and must not be committed again. |
| `data/health_history.json` | D | Append-only local health samples (status, timing, disk percent). No customer rows. Do not commit the new samples. |
| `docs/IT_IMPORT_RESULT.md` | D | Generated import summary. Timestamp `2026-12-01T09:09:45Z`, source name `accounts.xlsx`, counts only. It states credential secrets were excluded. It does not contain a secret. Do not commit the regenerated file. |
| `sync.ffs_db` | E | Binary FreeFileSync database, already tracked. May hold local paths. Not inspected. Do not commit the new bytes. |

### Untracked files

| Path | Class |
|---|---|
| `tests/test_phase4_lab_guard.py` | A |
| `frontend/src/routes/AnalyticsRoute.tsx` | B |
| `frontend/src/components/hr/HrWorkspaceHeader.tsx` | B |
| `frontend/src/components/sales/SalesWorkspaceHeader.tsx` | B |
| `frontend/src/components/projects/ProjectWorkspaceViewSwitch.tsx` | B |
| `docs/PROTRACK_RELEASE_READINESS_AUDIT.md` | A |
| `docs/PROTRACK_RELEASE_READINESS_ACTION_PLAN.md` | A |
| `docs/PROTRACK_GATE_2_RELEASE_PREPARATION_REPORT.md` | A |
| `docs/PROTRACK_GATE_2_1_TEST_SAFETY_AND_SCOPE_REPORT.md` | A |
| `docs/PROTRACK_GATE_2_2_REGRESSION_TRIAGE_REPORT.md` | A |
| `docs/PROTRACK_GATE_2_3_REGRESSION_RESOLUTION_REPORT.md` | A |
| `docs/PROTRACK_GATE_2_4_RELEASE_BLOCKER_CLOSURE_ASSESSMENT.md` | A |
| `docs/PROTRACK_GATE_2_5_RELEASE_SCOPE_REVIEW.md` | A, this file, after the owner accepts the packet |
| `docs/STAGE_4_PRE_IMPLEMENTATION_AUDIT.md` | B |
| `docs/STAGE_4_ANALYTICS_CONSOLIDATION_IMPLEMENTATION_REPORT.md` | B |
| `docs/STAGE_5_PRE_IMPLEMENTATION_AUDIT.md` | B |
| `docs/STAGE_5_HR_SALES_ADMIN_CONSOLIDATION_IMPLEMENTATION_REPORT.md` | B |
| `docs/STAGE_6_PRE_IMPLEMENTATION_UI_AUDIT.md` | B |
| `docs/STAGE_6_SHARED_UI_STANDARDIZATION_IMPLEMENTATION_REPORT.md` | B |

No frontend `dist/` directory is in the status list. `uploads/` and `*.db` are gitignored and were not modified in a way Git reports. `.env` is gitignored and is not in the status list. Its contents were not read.

## 6. Logical change grouping

### Test safety

Files: `tests/pg_phase4_support.py`, the five PostgreSQL test modules, `tests/test_sqlite_pg_loader.py`, `tests/test_phase4_lab_guard.py`.

Summary: pytest no longer migrates a lab database unless `PROTRACK_PHASE4` is exactly `migrate-lab`.

Dependencies: none on the UI work.

Risk: low. The change is fail-closed.

Test evidence: Gate 2.1 guard tests. Fresh suite not repeated in Gate 2.5.

Proposed status: **INCLUDE**.

### Regression fixes

Files: `settings.py`, `quote_import_service.py`, historical import schema and service, the three IT services, and the tests named in the Gate 2.2 and 2.3 rows above. `system.py` belongs here as the small security-policy correction from Gate 2.

Dependencies: none beyond current HEAD.

Risk: the historical default now skips duplicate weeks. Folder and master imports were not switched. The IT change stores a model without a make master during import only.

Test evidence: Gate 2.2 recheck (13 passed, 9 then remaining). Gate 2.3 recheck of the nine plus the historical and IT modules (16 passed) and a 12-passed finance/PDF group. Not re-run in Gate 2.5.

Proposed status: **INCLUDE**.

### Finance incomplete totals

Files: `dashboard_service.py`, `fy_turnover_service.py`, `receivables_service.py`, `management/business.py`, `FinanceFyTurnoverSection.tsx`, `FinanceOverviewPanel.tsx`, `FinanceQuotesPanel.tsx`.

Summary: a quote with no locked conversion rate is excluded from INR sums and the payload says the total is incomplete. Previously a missing rate could contribute a zero. This matches the currency work already in `c7aafad`, but these lines are still dirty.

Dependencies: the currency commits already in HEAD.

Risk: finance reports change for quotes that lack a rate. RR-11 is unsigned.

Test evidence: no fresh test of these dirty lines in Gate 2.5. Gate 2.3 did not cover FY turnover or the management cockpit.

Proposed status: **REVIEW REQUIRED**.

### Customer list, delete, and sales portfolio

Files: `router_factory.py`, `customer.py`, `master_data_delete_service.py`, `sales_allocation_service.py`.

Summary: inactive customers disappear from the default list and from the sales portfolio. A delete that would break a foreign key returns 409. Delete checks name sales children, contacts, and activities.

Dependencies: sales models already committed in the 14 commits.

Risk: users who relied on seeing inactive customers in the default list will not see them. Authorization of delete is unchanged; the failure mode changes from a database error to 409.

Test evidence: not re-run in this gate. Sales tests exist on HEAD from the 14 commits. They do not prove these dirty lines.

Proposed status: **REVIEW REQUIRED**.

### Usability UI

Files: the frontend pages, sidebars, breadcrumbs, shared headers, `permissions.ts`, `App.tsx`, `AnalyticsRoute.tsx`, `HrWorkspaceHeader.tsx`, `SalesWorkspaceHeader.tsx`, `WorkforceViewSwitch.tsx`, `ProjectWorkspaceViewSwitch.tsx`, `ProjectTable.tsx`, `ProjectBoardList.tsx`, `Ai.ts`, `test_planning_board.py`, `resource-planning.spec.ts`, and the Stage 4–6 reports.

Summary: analytics, HR, and sales navigation collapse onto shared headers. Stage reports mark those stages PARTIAL. Tables and dialogs were not restyled. Planning-board cards gain description and milestone counts.

Dependencies: routes and modules already on HEAD. `App.tsx` will not build without the untracked `AnalyticsRoute.tsx`. The HR and sales pages will not build without the untracked headers if those imports are in the dirty pages.

Risk: Playwright was not run. ESLint was red at Gate 1 and was not cleaned. A partial stage can ship a nav change the owner has not accepted.

Test evidence: Stage 6 and Gate 1 frontend `tsc` and `npm run build` passed on an earlier tree. Gate 2.5 did not rebuild. `test_planning_board.py` was not re-run here.

Proposed status: **REVIEW REQUIRED**. If included, the untracked headers and `AnalyticsRoute.tsx` must be in the same commit as the pages that import them.

### Release documentation

Files: `.env.example`, both frontend env examples, `deploy/README.md`, the audit, the action plan, and the Gate 2 through 2.4 reports. This Gate 2.5 report joins them after review.

Dependencies: should be committed with the code they describe, or immediately after it.

Risk: low. They do not change runtime by themselves.

Proposed status: **INCLUDE** with the matching code groups. Stage 4–6 reports follow the usability decision, not the regression decision.

### Already committed programme

Not a dirty-tree group. The 14 commits are the branch. Recommended decision: **INCLUDE** as the base, because dropping them rewrites history. Do not treat them as freshly validated by Gates 2.1–2.4. Those gates validated the dirty regression fixes on top of this HEAD.

## 7. Candidate release scope

If the owner accepts every **INCLUDE** and **REVIEW REQUIRED** row, the candidate is:

- HEAD `c7aafad` unchanged.
- Plus groups: test safety, regression fixes, finance incomplete totals, customer/sales delete behaviour, usability UI, and the matching docs.
- Minus the four exclusion paths in section 8.

If the owner defers usability, the candidate is still buildable only when no dirty page imports an untracked file. `App.tsx` currently imports `AnalyticsRoute`. Deferring usability means reverting that import as well, which this gate will not do. The owner has to choose include-together or a later revert. This packet does not revert anything.

If the owner defers finance incomplete totals, the UI files in that group must be deferred with the services. Shipping the panels without the payload fields, or the fields without the panels, is a mismatch.

## 8. Proposed exclusions

| Path | Reason |
|---|---|
| `app/api/v1/__pycache__/router_factory.cpython-313.pyc` | Generated bytecode. The `.py` change is the source. |
| `data/health_history.json` | Local health samples appended by running the app or tests. |
| `docs/IT_IMPORT_RESULT.md` | Regenerated import log. Not a product change. |
| `sync.ffs_db` | Local sync database. Do not read it into the release. |
| `frontend/dist/` | Not dirty now. Keep it out if a build creates it. |
| `*.db`, `Backups/`, `uploads/`, `.env` | Gitignored. Databases and secrets stay out. |
| `docs/migration-sources/*.xlsx` | Gitignored workbooks. The IT test reads a local copy. Do not add them. |

Nothing in this list was deleted.

## 9. Sensitive-file assessment

| Path | Finding |
|---|---|
| `.env` | Not in the status list. Not opened. |
| `.env.example` and frontend examples | Placeholders and empty secret names. No live secret was copied into this report. |
| `sync.ffs_db` | Binary, already tracked, content not opened. Treat as local. |
| `data/health_history.json` | Machine health samples only. |
| `docs/IT_IMPORT_RESULT.md` | Counts and a workbook name. States that credential columns were excluded. No credential value is in the file. |
| `docs/migration-sources/` | Not part of the dirty list. Still the place real IT spreadsheets can live. Leave gitignored. |

No file required the inventory to stop. No secret value is recorded here.

## 10. Release scope risks

- The 14 commits and the dirty tree together are one candidate only after the owner accepts the dirty groups. HEAD alone lacks the Gate 2.2 and 2.3 fixes that the tests now expect.
- `App.tsx` depends on untracked `AnalyticsRoute.tsx`. HR and sales pages depend on untracked headers. Splitting those commits breaks the frontend build.
- Finance UI and finance services in the incomplete-total group must move together.
- Customer list default now filters `is_active`. That is a behaviour change on top of the sales module, not a usability-only edit.
- SQLite startup (139 steps, table rebuilds) is unchanged. RR-02 stays open. Shipping this scope does not close it.
- Backup, production config, full-suite, and finance sign-off are unchanged. RR-04, RR-05, RR-06, and RR-11 stay open.
- Tenant isolation tests were made safe to skip. They were not executed against PostgreSQL in this gate.
- Playwright expectations changed and Playwright was not run.
- ESLint remains red from Gate 1. That evidence is historical.

No additional test run and no schema migration were performed in Gate 2.5.

## 11. Proposed commit grouping

Do not create these commits until the owner marks the matrix.

| Order | Title | Files | Purpose | Depends on | Evidence | Risk | Recommend |
|---|---|---|---|---|---|---|---|
| 1 | Keep lab migrations opt-in | `tests/pg_phase4_support.py`, `tests/test_pg_phase4_workflow.py`, `tests/test_pg_rls_matrix.py`, `tests/test_pg_rls_runtime.py`, `tests/test_pg_rls_coverage.py`, `tests/test_pg_tenant_context.py`, `tests/test_sqlite_pg_loader.py`, `tests/test_phase4_lab_guard.py` | Stop an ordinary pytest run from migrating a lab database. | HEAD | Gate 2.1 | Low | Yes |
| 2 | Fix the isolated regressions found in Gates 2.2 and 2.3 | `app/api/v1/settings.py`, `app/api/v1/system.py`, `app/services/finance/quote_import_service.py`, historical schema and service, three IT services, and the eight test modules listed as class A regression tests | Public settings, legacy invoice clear, duplicate-week skip, IT asset number, stale PDF and date and aging and salary tests. | Commit 1 is independent and can be first or parallel | Gates 2.2 and 2.3 | Low for the fixes. Historical skip default is a behaviour change with a test. | Yes |
| 3 | Report finance totals as incomplete when a rate is missing | The four Python finance/management files and the three finance TSX panels | Do not treat a missing rate as zero. | Currency behaviour already in HEAD | Code inspection in this gate. No new test run. | Finance display changes. | Only if the owner marks REVIEW as include |
| 4 | Hide inactive customers and refuse unsafe deletes | `router_factory.py`, `customer.py`, `master_data_delete_service.py`, `sales_allocation_service.py` | Match sales data with archive-instead-of-delete. | Sales module already in HEAD | Code inspection. No new test run. | Default customer list changes. | Only if the owner marks REVIEW as include |
| 5 | Ship the partial usability navigation | All class B frontend files except the three finance panels, plus `Ai.ts`, `test_planning_board.py`, `resource-planning.spec.ts`, and the Stage 4–6 reports | One Analytics entry, one HR entry, shared headers, planning-board fields. | None on commits 3 or 4. Must include every untracked component the pages import. | Stage reports are PARTIAL. Build evidence is from Gate 1, not this gate. | UI not re-verified. Playwright unrun. | Only if the owner accepts a partial UI stage |
| 6 | Record the release-readiness notes | Env examples, `deploy/README.md`, audit, action plan, Gate 2 through 2.5 reports | Keep the written contract with the code. | After the code commits they describe | The reports themselves | Docs can drift if committed before the code decision | Yes, after the accepted code commits |

Excluded from every proposed commit: the pyc file, `data/health_history.json`, `docs/IT_IMPORT_RESULT.md`, `sync.ffs_db`.

## 12. Owner approval matrix

No row below is an approval. The owner still has to decide.

| Group | Files | Recommendation | Reason | Risk if included | Risk if excluded | Owner decision |
|---|---|---|---|---|---|---|
| 14 commits already on the branch | The range `ce3a660..c7aafad` | INCLUDE | They are HEAD. Rewriting them is out of scope. | Sales, tenant, and currency ship without a new full-suite run. | Not available without a history rewrite. | |
| Test safety | Eight test files in commit 1 | INCLUDE | Prevents an accidental lab migration. | None material. | The next full pytest can migrate a lab database again. | |
| Regression fixes | Gate 2.2 and 2.3 application and test files | INCLUDE | Defects and stale tests were evidenced and rechecked. | Duplicate-week skip becomes the default for single-file import. | The known SQLite failures return. | |
| Finance incomplete totals | Four services and three panels | REVIEW REQUIRED | Correct relative to the currency rule, not signed by finance. | Totals that used to show zero become “incomplete”. | Missing rates can still look like zero. | |
| Customer and delete behaviour | Router, customer CRUD, delete checks, sales portfolio | REVIEW REQUIRED | Tied to the sales module. Behaviour change. | Inactive customers vanish from default lists. | Deletes can still 500, and inactive rows stay in the portfolio. | |
| Usability UI | Frontend group and Stage 4–6 docs | REVIEW REQUIRED | Stages were closed as PARTIAL. | Unverified nav and an unrun Playwright change. | The dirty pages and untracked imports must be reverted together or the tree does not build. | |
| Release documents | Env examples, deploy README, gate reports, audit, action plan | INCLUDE | They describe the candidate. | A doc commit ahead of a rejected code group will be wrong. Commit them after the code decision. | The next person cannot see why the guards exist. | |
| Generated and local | pyc, health history, IT import result, `sync.ffs_db` | EXCLUDE | Not product source. | Local data and bytecode enter the release. | None. | |
| Schema redesign, backup rehearsal, production config, full suite, finance signature | No files in this packet close them | DEFER | RR-02, RR-04, RR-05, RR-06, RR-11 | Pretending they are closed. | Gate 3 stays blocked, which is correct. | |

## 13. Release baseline recommendation

Do not cut a release baseline from the dirty tree today.

The scope can become one candidate after the owner fills section 12 and the accepted groups are committed in the order in section 11. That hash would be a **preparation baseline**, not a release. RR-02, RR-04, RR-05, RR-06, and RR-11 would still block Gate 3.

Do not split the 14 existing commits. Do not drop them. Do not assume every dirty file belongs in the candidate. The recommended core, if the owner wants the smallest honest set, is test safety plus the regression fixes plus the release notes, with usability and the finance/customer behaviour left for an explicit yes.

Two release candidates are not required. One branch is enough if the deferred groups stay uncommitted. A second candidate would only be useful if the owner wants usability shipped on a different schedule from the regression fixes. That split is possible because those groups do not share files, except that `App.tsx` and the untracked route must stay together.

## 14. Remaining release blockers

| ID | After this gate |
|---|---|
| RR-01 | Still open until an owner-approved commit exists. This packet is the input to that decision. |
| RR-02 | Open. Startup architecture was not changed. |
| RR-04 | Partial. No new backup was taken. |
| RR-05 | Partial. Host still unverified. |
| RR-06 | Partial. No new suite was run. |
| RR-11 | Open. No finance signature. |

## 15. Safety confirmation

- Branch, HEAD, and ahead/behind were read from Git.
- Diffs were read for the files whose purpose was not already established in Gates 2.2–2.4.
- No file was reset, cleaned, stashed, deleted, or reverted.
- No commit, push, merge, tag, or deploy was run.
- No production host or production database was contacted.
- No migration was run.
- `PROTRACK_PHASE4` was not changed.
- Secret values were not printed.
- `sync.ffs_db` was not opened.

Stop here and wait for the owner to mark section 12.
