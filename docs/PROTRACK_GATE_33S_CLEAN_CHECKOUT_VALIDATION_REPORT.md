# ProTrack Gate 33S — Clean Checkout Validation

**Checkout status: PASS for the proposed source manifest**

A detached worktree of HEAD `1894745e4562197a2ebfdb7aaa65714b2d1aa286` cannot start until the untracked Sales opportunity modules are present. Those modules, plus the uncommitted directory edits from this gate, were copied into an isolated worktree. That worktree imported the application, completed startup, built the frontend, and ran the Sales tests. The original working tree was not committed, staged, reset, or cleaned.

## 1. What a bare checkout is missing

`app/main.py` calls `ensure_phase121_sales_opportunity_foundation`. `app/api/v1/api.py` includes `sales_opportunities.router`. `frontend/src/components/customers/OpportunityAccountSummary.tsx` imports `frontend/src/api/salesOpportunities.ts`. None of those targets are in commit `1894745`.

The exact missing startup and typecheck files are:

- `app/api/v1/sales_opportunities.py`
- `app/db/phase121_sales_opportunity_schema_sync.py`
- `app/models/sales_opportunity.py`
- `app/services/sales_opportunity_service.py`
- `frontend/src/api/salesOpportunities.ts`

`tests/test_sales_opportunities.py` is test-only. It is not imported at startup.

These files are not imported by the directory page or by `App.tsx`, and they were not copied:

- `frontend/src/pages/admin/SalesPipelinePage.tsx`
- `frontend/src/components/sales/OpportunityLookupField.tsx`

## 2. Worktree

Command, from the original repository:

`git worktree add --detach C:\Users\anumoh\AppData\Local\Temp\protrack-gate33s-checkout HEAD`

The worktree detached at `1894745`. The original branch stayed `cursor/customer-directory-search-since`. No commit was created in either tree.

Twenty source files were then copied from the original working tree into that worktree. The copy included the six opportunity files above and the directory files changed in this gate:

- `app/api/v1/sales_customer_directory.py`
- `app/services/sales_customer_directory_service.py`
- `frontend/src/api/salesCustomers.ts`
- `frontend/src/pages/admin/SalesCustomersPage.tsx`
- `tests/test_sales_customer_directory.py`

It also included the existing uncommitted files that the opportunity modules already depend on in this working tree:

- `app/core/access_control.py`
- `frontend/src/config/accessControl.ts`
- `app/models/sales.py`
- `app/services/master_data_delete_service.py`
- `app/services/sales_work_queue_service.py`
- `app/services/sales_work_service.py`
- `frontend/src/api/salesWorkQueue.ts`
- `frontend/src/components/customers/CustomerSalesSection.tsx`
- `frontend/src/pages/admin/SalesWorkQueuePage.tsx`

Not copied: finance edits, `router_factory.py`, `tests/test_finance_currency_rollup.py`, `sync.ffs_db`, `data/health_history.json`, `docs/IT_IMPORT_RESULT.md`, bytecode, pipeline page, lookup field, and environment files.

The worktree index was not updated with `git add`. `git status` there shows those paths as local modifications and untracked files only.

## 3. Results

All commands used `PYTHONDONTWRITEBYTECODE=1` and `PROTRACK_FX_LIVE=0`. Databases were new files under the user temp directory.

| Check | Command context | Result |
| --- | --- | --- |
| Import | `PYTHONPATH` set to the worktree, `DATABASE_URL` pointed at `protrack_gate33s_checkout.db` | `import app.main` printed `import-ok`, exit code 0 |
| Startup | `python -m uvicorn app.main:app --host 127.0.0.1 --port 8097` in the worktree, database `protrack_gate33s_worktree_boot.db` | Log line `Application startup complete`. `GET /health` returned HTTP 200 |
| Frontend | `npm ci` then `npm run build` in the worktree `frontend` | `npm ci` exit code 0, 281 packages. Build exit code 0, built in 812ms. Existing MUI import warnings and chunk-size warning only |
| Tests | `python -m pytest tests/test_sales_customer_directory.py tests/test_sales_opportunities.py -q --tb=line` in the worktree, database `protrack_gate33s_worktree_tests.db` | **15 passed**, 99 warnings, 43.11s, exit code **0** |

No `protrack.db`, password file, or machine sync database was required. Frontend dependencies came from `npm ci` inside the worktree, not from the original `node_modules`.

## 4. Release consequence

The proposed manifest builds and starts. Commit `1894745` alone does not, because the opportunity modules are still untracked and the directory completion is still an unstaged edit. This gate did not commit that manifest.

The worktree remains at `C:\Users\anumoh\AppData\Local\Temp\protrack-gate33s-checkout`. It was not removed, because removing it would change the original repository’s worktree registry. The original index is still empty.
