# ProTrack Gate 35 — Full Regression

**Gate status: PARTIAL**

The working tree’s backend suite passed on disposable SQLite, and the frontend typecheck and production build passed. The current commit is not a reproducible checkout. ESLint does not pass. PostgreSQL was not executed. Nothing was staged, committed, pushed, or deployed.

## 1. Repository baseline

| Item | Value |
| --- | --- |
| Root | `C:\Users\anumoh\Documents\Coding\ProTrack` |
| Branch | `cursor/customer-directory-search-since` |
| HEAD | `1894745e4562197a2ebfdb7aaa65714b2d1aa286` |
| Subject | Let the customer directory search by id and filter by customer since. |
| Parent | `21bc91599149d6eca52f4f92237b11d834eef996` |
| Index | Empty at the start and at the end of this gate |

Tracked modifications present and preserved:

- Sales directory and opportunity-related source: `app/api/v1/sales_customer_directory.py`, `app/services/sales_customer_directory_service.py`, `app/core/access_control.py`, `app/models/sales.py`, `app/services/master_data_delete_service.py`, `app/services/sales_allocation_service.py`, `app/services/sales_work_queue_service.py`, `app/services/sales_work_service.py`, `frontend/src/api/salesCustomers.ts`, `frontend/src/api/salesWorkQueue.ts`, `frontend/src/components/customers/CustomerSalesSection.tsx`, `frontend/src/config/accessControl.ts`, `frontend/src/pages/admin/SalesCustomersPage.tsx`, `frontend/src/pages/admin/SalesWorkQueuePage.tsx`, `tests/test_sales_customer_directory.py`
- Finance label files and `tests/test_finance_currency_rollup.py`
- `app/api/v1/router_factory.py`
- `docs/PROTRACK_GATE_33_SALES_COMPLETION_REPORT.md`
- Generated or local: `app/api/v1/__pycache__/router_factory.cpython-313.pyc`, `data/health_history.json`, `docs/IT_IMPORT_RESULT.md`, `sync.ffs_db`

Untracked source required for startup:

- `app/api/v1/sales_opportunities.py`
- `app/db/phase121_sales_opportunity_schema_sync.py`
- `app/models/sales_opportunity.py`
- `app/services/sales_opportunity_service.py`
- `frontend/src/api/salesOpportunities.ts`
- `tests/test_sales_opportunities.py`

Untracked and not imported by the running app routes:

- `frontend/src/pages/admin/SalesPipelinePage.tsx`
- `frontend/src/components/sales/OpportunityLookupField.tsx`

Ignored generated and local artifacts include `.env.development`, `.pytest_cache/`, `.ruff_cache/`, `Backups/`, and most `__pycache__` files. The tracked `router_factory` bytecode file is still a working-tree modification. `.env.development` was not opened.

Existing reports read as context, not as a substitute for this run:

- `docs/PROTRACK_GATE_32_MASTER_CHANGE_INVENTORY_REPORT.md` (committed inventory; counts are stale)
- `docs/PROTRACK_GATE_33_SALES_COMPLETION_REPORT.md` (updated by Gate 33S, now a tracked modification)
- `docs/PROTRACK_GATE_33S_CLEAN_CHECKOUT_VALIDATION_REPORT.md` (untracked)
- `docs/PROTRACK_GATE_34_RELEASE_FREEZE_REPORT.md` (untracked, written before the directory commit)

There is no separate Gate 33R file. Gate 33R content was committed inside `docs/PROTRACK_GATE_33_SALES_COMPLETION_REPORT.md` and then replaced by the Gate 33S text.

## 2. Source reproducibility

A new detached worktree of HEAD was created at `C:\Users\anumoh\AppData\Local\Temp\protrack-gate35-bare`.

Bare import, with `PYTHONPATH` set to that worktree and `DATABASE_URL` pointed at a new temp SQLite file:

`python -c "import app.main"`

Exit code **1**. `app/api/v1/api.py` cannot import `sales_opportunities` because that module is not in the commit. This is not a manually repaired checkout. The branch alone does not start.

The proposed manifest was then copied into that same worktree. It is the six opportunity files above, the uncommitted directory files, and the uncommitted opportunity-adjacent files listed in section 1. The pipeline page and lookup field were not copied. No secrets, bytecode, `sync.ffs_db`, or `protrack.db` were copied.

After the copy:

- `import app.main` printed `import-ok`, exit code 0.
- `python -m uvicorn app.main:app --host 127.0.0.1 --port 8099` logged `Application startup complete`. `GET /health` returned HTTP 200. Database file: `protrack_gate35_manifest_boot.db`.
- `npm ci` then `npm run build` in the worktree `frontend`: exit code **0**, built in 740ms.

The copy proves the proposed file set. It does not make commit `1894745` independently reproducible.

Required configuration templates, names only: `.env.example` and `frontend/.env.example`. Production startup expects `PROTRACK_SECRET_KEY`, `PROTRACK_ENCRYPTION_KEY`, and a PostgreSQL `DATABASE_URL` for the application role. The example still shows `sqlite:///./protrack.db` and `INTERNAL_RELEASE=true`.

Opportunity modules are required for process startup and for the committed account summary, not only for a pipeline screen. The customer directory service does not import them. The directory still cannot boot from `app.main` without them, because `api.py` imports them at startup.

## 3. Backend test results

Command, from the original repository:

`python -m pytest tests -q --tb=line`

Environment: `PYTHONDONTWRITEBYTECODE=1`, `PROTRACK_FX_LIVE=0`, `PROTRACK_PHASE4` unset, `PROTRACK_RUN_PG_LOADER` unset, `PROTRACK_APP_DATABASE_URL` unset, `DATABASE_URL=sqlite:///C:/Users/anumoh/AppData/Local/Temp/protrack_gate35_full.db`.

| Result | Count |
| --- | --- |
| Passed | 1573 |
| Failed | 0 |
| Skipped | 17 |
| Warnings | 9621 |
| Duration | 3385.27s |
| Exit code | 0 |
| Database | SQLite file, not `protrack.db` |

The 17 skips are the PostgreSQL lab tests that refuse to run unless `PROTRACK_PHASE4=migrate-lab` and a loopback lab URL are set (16 tests across `test_sqlite_pg_loader.py`, `test_pg_rls_runtime.py`, `test_pg_tenant_context.py`, `test_pg_rls_matrix.py`, `test_pg_rls_coverage.py`, and `test_pg_phase4_workflow.py`) plus one quote-PDF test that skips when a machine-specific OneDrive file is absent. Those lab tests were not pointed at production and were not opted in. `PROTRACK_PHASE4` was not modified.

Warnings are existing deprecations: `datetime.utcnow`, HTTPX/Starlette, and `HTTP_422_UNPROCESSABLE_ENTITY`.

No test file was excluded from collection. The suite covers authentication, users and roles, projects, milestones, planning board, timesheets, finance and currency, predictive and analytics, sales directory and opportunities, HR, IT, reports, and administration. There is no test module named QA or MDES.

## 4. Frontend results

Working tree `frontend`:

| Check | Result |
| --- | --- |
| `npx tsc -b --pretty false` | Exit code 0 |
| `npm run build` | Exit code 0, built in 941ms |
| `npm run lint` | Exit code 1. **157 errors, 57 warnings** |

`SalesCustomersPage.tsx` is not in the lint error list. The errors are existing React hook, refresh, and assignment findings across admin, IT, finance, and e2e helpers. The production build also printed the existing MUI `isFirefox` / `isJSDOM` warnings and the chunk-size warning. npm printed `Unknown env config "devdir"`.

Route check from `App.tsx` and the running shell: `/projects`, `/planning-board`, `/finance`, `/predictive`, `/hr`, `/it`, and `/sales/customers` are registered. `/sales/pipeline` redirects to `/sales/customers`. No frontend route or label named QA or MDES was found.

## 5. Browser validation

Disposable API `http://127.0.0.1:8098`, Vite `http://127.0.0.1:5180`, database `protrack_gate35_browser.db`. This is a separate file from the pytest database.

| Action | Result |
| --- | --- |
| Sign in as the disposable admin | Landed on `/dashboard`. |
| Theme | Page background `rgb(247, 248, 252)`, text `rgb(24, 43, 73)`. |
| Sidebar | Dashboard, Projects, Finance, HR, IT Dashboard, and Customers are present. Sales contains Customers only. |
| `/projects` | Embedded planning board. One active tool `G35-1`, Designer Unassigned, Surfacer Unassigned, Projects List control, and the text that teams without active work stay hidden. |
| `/planning-board` | Live board header, Home, and Sign out. The engineering sidebar group labels were not the page heading. |
| `/finance` | Financial command center. Child links Analytics and Predictive Intelligence. The word Pipeline on this page is the sentence “Pipeline projections are in Annual Plan.” It is not the sales pipeline screen. No incomplete-rate subtitle appeared, which matches an empty quote set. |
| `/predictive` | Title Predictive Intelligence. |
| `/hr` | HR dashboard with onboarding, training, exit, past employees, and process audit. |
| `/it` | IT dashboard with inventory, Help Desk, licenses, and virtual seats. Counts were zero. |
| `/sales/customers` | Alpha Mills listed with customer since `2018-01-15`. Columns menu includes Earlier and Later. |
| Customer since from `2020-01-01` | No rows. Alpha Mills, dated 2018-01-15, was excluded. |
| Customer owner search “Priya” | Option “Priya Owner”. |
| `/sales/pipeline` | Address became `/sales/customers`. |
| Logout | Address became `/login`. |

Contact editing, primary change, duplicate rejection, and view-only HTTP 403 were exercised in Gate 33S on another disposable database. They were not repeated click-by-click in this session. This session did confirm the directory page, column controls, since filter, and owner name search.

## 6. Module summary

| Module | Result |
| --- | --- |
| Authentication and shell | Browser login and logout passed. Suite includes auth tests and passed. |
| Projects and planning board | Browser board, list control, designer/surfacer labels, and wall route passed on one seeded project. Suite passed. Historical and On Hold boards were not populated in this disposable database. |
| Timesheets | Covered by the passing suite. Not clicked in the browser. |
| Finance | Overview, Analytics, and Predictive links rendered. Currency suite, including the uncommitted unconverted-quote test, passed on SQLite. Incomplete-rate label was not shown because this database had no quotes. |
| Sales directory | Listing, since filter, owner name search, and column controls passed in the browser. Suite passed. |
| Sales opportunities | Tests passed. Startup depends on untracked modules. Pipeline page is not in navigation. |
| HR and IT | Both dashboards opened. Related suite tests passed. |
| QA and MDES | No route, nav label, or test package with those names. |
| Reports and admin | Covered by the passing suite. Not clicked beyond the shell. |

## 7. Failures and warnings

No backend test failed. Frontend lint failed as recorded above. Runtime warnings on the disposable API were the expected development notices: unset `PROTRACK_SECRET_KEY`, unset `PROTRACK_ENCRYPTION_KEY`, and `INTERNAL_RELEASE` true.

## 8. Findings

### P0

None observed in this gate.

### P1 — Clean checkout of the commit fails

- Module: application startup.
- Evidence: bare worktree import of `1894745` raises `ImportError: cannot import name 'sales_opportunities'`.
- Reproduction: `git worktree add --detach <new-dir> 1894745`, then `python -c "import app.main"` with `PYTHONPATH` set to that directory.
- Release impact: a checkout of the branch cannot boot or typecheck the account summary.
- Recommended action: commit the proposed manifest in a later review. Do not commit from this gate.
- Work type: code commit. Not a migration.

### P1 — PostgreSQL execution and upgrade path are unproven

- Module: database.
- Evidence: ports 5432 and 54329 on loopback were closed. No `psql` or `docker` command was available. Alembic revisions `001` through `006` are PostgreSQL-only, and `001` builds tables with `create_all` rather than incremental customer, project, finance, and sales changes. Downgrade of every revision raises `RuntimeError` and tells the operator to restore a backup.
- Reproduction: attempt a local PostgreSQL connection on 5432 or 54329; read `alembic/versions/001_r1_baseline.py` through `006_operational_evidence.py`.
- Release impact: SQLite success is not evidence that production PostgreSQL will start, migrate, or preserve data.
- Recommended action: run the lab PostgreSQL suite and a fresh `001`–`006` database on a disposable server. Do not use production.
- Work type: operational verification, then migrations if the lab shows drift.

### P2 — Directory contacts and opportunity contacts are different tables

- Module: Sales.
- Evidence: the directory edits `contacts`. `SalesOpportunity.primary_contact_id` references `sales_contacts.id`. `SalesAccountActivity.contact_id` also references `sales_contacts.id`.
- Reproduction: read `app/models/models.py` `Contact`, `app/models/sales.py` `SalesContact`, and `app/models/sales_opportunity.py`.
- Release impact: a person edited in the customer directory is not the opportunity contact row.
- Recommended action: decide which table is canonical before production sales use. Do not drop either table in this gate.
- Work type: code and, if the tables are merged, a migration.

### P2 — Opportunity activity column is added without a foreign key

- Module: Sales.
- Evidence: `phase121_sales_opportunity_schema_sync.py` runs `ALTER TABLE sales_account_activities ADD COLUMN opportunity_id` and does not add the foreign key declared on the model.
- Release impact: an upgraded database can store an opportunity id that does not point at a row.
- Recommended action: add the constraint in a reviewed PostgreSQL migration after a lab check.
- Work type: migration.

### P2 — ESLint fails

- Module: frontend.
- Evidence: `npm run lint` exit 1, 157 errors, 57 warnings. The new sales page is not among them.
- Release impact: lint is not a clean release signal. Typecheck and production build did pass.
- Recommended action: treat as existing debt unless a later gate makes lint blocking.
- Work type: code.

### P2 — Backup and restore are not rehearsed

- Module: operations.
- Evidence: no backup or restore was run. Existing readiness notes still leave the production database choice open. This gate did not edit those notes and did not open production.
- Release impact: a failed PostgreSQL cutover has no rehearsed restore.
- Recommended action: take and restore a backup on a non-production copy before deployment.
- Work type: operational.

### P3

- Column order uses Earlier/Later and the existing browser column list. It is not drag-and-drop.
- A customer with an empty stored `customer_since` stays outside a since window.
- A fresh `npm ci` reports 22 dependency vulnerabilities. That audit was not used as a reason to change packages.
- QA and MDES have no application entry point to regress.

## 9. Safety confirmation

No staging, commit, push, merge, rebase, tag, deploy, reset, clean, stash, or discard. No production database connection. No migration created or applied. No customer or historical data deleted. `PROTRACK_PHASE4` was not modified. The original index is empty. Both Gate 35 reports are untracked.
