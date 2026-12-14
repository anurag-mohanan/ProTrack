# ProTrack release-candidate readiness

**Release status: NOT READY**

Prepared during Gate 33R. HEAD was not moved. Nothing was staged, committed, pushed, or deployed. Passing tests do not make this tree production-ready.

## 1. Current release baseline

| Item | Value |
| --- | --- |
| Branch | `rca/shared-regression-recovery` |
| HEAD | `21bc91599149d6eca52f4f92237b11d834eef996` |
| Subject | Show the planning board in the pearl shell and group Finance analytics. |
| Upstream | Matches `origin` at the start of Gate 33R |
| Index | Empty |
| Tags | None |

`21bc915` contains the pearl tokens, the Projects board inside the shell, the light wall-monitor layout, Finance navigation, and the customer directory from `42d2d6a`. It does not contain the Sales opportunity modules that `app/main.py` and `app/api/v1/api.py` import.

## 2. Sales completion status

**PARTIAL.** See `docs/PROTRACK_GATE_33_SALES_COMPLETION_REPORT.md`.

The directory is the Sales landing experience. Pipeline routes redirect to Customers. Fresh directory and opportunity tests passed on a temporary SQLite file. Open gaps remain: no column drag, no owner picker on the page, contact field editing is not on the page, and the since filter was not clicked in a browser on this HEAD.

## 3. Wider module validation status

| Area | Status on this HEAD |
| --- | --- |
| Sales directory | Fresh API tests passed. Browser not repeated. |
| Sales opportunity API | Fresh tests passed while the untracked modules were present on disk. A clean checkout does not include them. |
| Projects board and wall layout | In `21bc915`. Last browser evidence is Phase 31, recorded at `42d2d6a` plus a dirty tree. Not rerun here. |
| Finance navigation | In `21bc915`. Same Phase 31 limit. |
| Finance incomplete-rate labels | Still unstaged. Not rechecked. |
| Restored finance regression test | Still unstaged. Last recorded run was Gate 2.19 on `5fe739c`, not this HEAD. |
| HR, IT, QA, MDES | Not exercised in this pass. |
| Authentication | Covered only as the directory permission checks inside the sales tests. |

## 4. Test and build evidence

Run on this working tree, 14 December 2026:

- `python -m pytest tests/test_sales_customer_directory.py tests/test_sales_opportunities.py -q --tb=line`
- Database: `C:\Users\anumoh\AppData\Local\Temp\protrack_gate33r_sales.db`
- `PROTRACK_FX_LIVE=0`
- **14 passed**, 92 warnings, 39.97s, exit 0

- `npx tsc -b --pretty false` in `frontend`: exit 0
- `npm run build` in `frontend`: exit 0, 1.13s, existing MUI and chunk-size warnings

Not run on `21bc915`:

- Planning-board tests
- Finance currency tests
- Full backend suite
- Browser flows
- PostgreSQL

Phase 31’s 19 passed tests and browser notes are not evidence for this commit.

## 5. PostgreSQL and migration readiness

Not established.

Opportunity tables are created by untracked `phase121` startup sync. There is no Alembic revision for them in this tree. The untracked PostgreSQL foreign-key note was not applied. SQLite success does not show that PostgreSQL will create the nullable `opportunity_id` column in a safe order.

No production database was opened. No migration was created or applied.

## 6. Backup and restore readiness

Not verified. No backup was taken and no restore was rehearsed. `docs/PROTRACK_RELEASE_READINESS_ACTION_PLAN.md` still lists the production database choice as open. That file was not edited.

## 7. Production configuration and security

Not verified in this pass.

`.env.development` is ignored and was not opened. No secret was copied into a report. The export-opportunity special and the HTTP 409 delete handler are still unstaged working-tree changes. They are not in `21bc915`.

## 8. Deployment and rollback

Not ready to deploy.

`21bc915` is already on `origin`. Deploying that commit alone fails at import time because the opportunity modules are absent. Rollback of that commit is a normal git revert and was not rehearsed. Rollback of a future opportunity commit would also have to deal with tables created at startup. That was not tested.

There is no release tag.

## 9. Outstanding blockers

1. Untracked opportunity modules are imported by HEAD. A clean checkout cannot start.
2. Sales directory gaps in section 2 are still open.
3. Finance regression test and finance label files are uncommitted and were not rerun on this HEAD.
4. HTTP 409 delete handling and the active-only allocation filter are still unstaged and undecided.
5. PostgreSQL, backup, restore, production configuration, and deploy rollback are unverified.
6. Generated files (`router_factory` bytecode, `sync.ffs_db`, `health_history.json`, `docs/IT_IMPORT_RESULT.md`) must stay out of commits.

## 10. Files proposed for a later commit

Do not stage these until a separate authorization. Use exact paths. Do not use `git add .`.

**First, so HEAD can start** — only if `tests/test_sales_opportunities.py` is accepted as the check above:

- `app/models/sales_opportunity.py`
- `app/db/phase121_sales_opportunity_schema_sync.py`
- `app/services/sales_opportunity_service.py`
- `app/api/v1/sales_opportunities.py`
- `frontend/src/api/salesOpportunities.ts`
- `tests/test_sales_opportunities.py`
- `app/core/access_control.py`
- `frontend/src/config/accessControl.ts`
- `app/models/sales.py`
- `app/services/master_data_delete_service.py`
- `app/services/sales_work_queue_service.py`
- `app/services/sales_work_service.py`
- `frontend/src/api/salesWorkQueue.ts`
- `frontend/src/components/customers/CustomerSalesSection.tsx`
- `frontend/src/pages/admin/SalesWorkQueuePage.tsx`

Suggested message: `Add the sales opportunity modules already imported at startup`

**Directory correction from this pass**, after review:

- `app/services/sales_customer_directory_service.py`
- `frontend/src/pages/admin/SalesCustomersPage.tsx`
- `frontend/src/components/sales/SalesWorkspaceHeader.tsx`
- `tests/test_sales_customer_directory.py`

Suggested message: `Let the customer directory search by id and filter by customer since`

**Separate decisions, not part of those two commits:**

- `tests/test_finance_currency_rollup.py`
- `app/services/finance/dashboard_service.py`
- `app/services/finance/receivables_service.py`
- `frontend/src/components/finance/FinanceFyTurnoverSection.tsx`
- `frontend/src/components/finance/FinanceOverviewPanel.tsx`
- `frontend/src/components/finance/FinanceQuotesPanel.tsx`
- `app/api/v1/router_factory.py`
- `app/services/sales_allocation_service.py`

**Exclude:**

- `frontend/src/pages/admin/SalesPipelinePage.tsx`
- `frontend/src/components/sales/OpportunityLookupField.tsx`
- bytecode, `sync.ffs_db`, `data/health_history.json`, `docs/IT_IMPORT_RESULT.md`
- historical Gate 2.17–2.20 and Phase 24 notes, unless someone explicitly wants them as documentation of older commits

These two Gate 33R / readiness reports stay untracked until that decision.
