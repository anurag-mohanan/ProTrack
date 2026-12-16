# ProTrack major release QA master report

Programme: ProTrack Major Release — Pearl Futuristic.

Overall status: **NOT READY**. Automated tests on the current working tree passed. The release acceptance criteria are not met. PostgreSQL was not verified, a clean checkout of HEAD cannot start, ESLint fails, and most modules were route-checked rather than workflow-tested.

## Baseline

- Repository: `C:\Users\anumoh\Documents\Coding\ProTrack`
- Branch: `cursor/customer-directory-search-since`
- HEAD: `29b9d79bad64969fb1d835048469435250a0fb3e`
- Subject: Let the customer directory assign owners by name and edit contact details.
- Backend version default: `1.0.0` RC5 (`APP_VERSION`, `RELEASE_CANDIDATE` in `app/core/config.py`)
- Frontend version: `1.0.0-rc5` (`frontend/package.json`)
- Database for this audit: disposable SQLite only. `PROTRACK_PHASE4` was not set. Ports 5432 and 54329 were closed. `psql` and `docker` were not on PATH.
- Index: empty throughout. No commit, push, tag, or deployment.

Pre-existing dirty files were preserved. This gate also changed `app/services/ai/modules/executive_wall.py` so planning-board actual hours use the official approved-timesheet total.

## Test strategy

Workstreams, with no invented staff assignments:

| Workstream | What was actually done |
| --- | --- |
| Functional QA | Route load and one synthetic project/customer seed. Not every form or calculation was clicked. |
| UI/UX QA | Pearl shell, Projects card, sidebar, wall, and two viewport widths. |
| API and backend QA | Auth, validation, missing id, and four read timings, plus the full pytest suite. |
| Security and permission QA | Unauthenticated and invalid-login checks as Admin only. No second role was exercised in the browser. |
| Regression QA | `python -m pytest tests -q --tb=line` on a disposable SQLite file. |
| Integration QA | Confirmed the wall/project hours mismatch and aligned the wall with `batch_calculate_hours`. Other cross-module flows were not clicked. |

## Feature inventory from source

Implemented routes in `frontend/src/App.tsx` include login, dashboard, projects and project workspace, archived projects, planning board, timesheets, approvals, customers and the sales directory, finance, analytics, predictive, management, HR and its process pages, performance, help desk, IT operations, admin settings and audit, workforce, calendar, reports, and the assistant.

Sales pipeline, contacts, portfolio, and work-queue routes redirect to `/sales/customers`. `SalesPipelinePage` exists only as an untracked file and is not mounted.

QA as a requirements/checklist module and MDES as an estimating module are **not implemented**. The only QA behaviour in the UI is a project milestone acknowledgement flag. `/qa` and `/mdes` render “does not exist or you do not have access.”

Roles in `app/core/access_control.py` include Admin, engineering roles, directors, and Office Administrator. Admin holds every module. This browser session used only the disposable Admin account.

## Module results

| Module | Status | Evidence |
| --- | --- | --- |
| Dashboard | PARTIAL | `/dashboard` loaded in the pearl shell (`rgb(247, 248, 252)` / `rgb(24, 43, 73)`). Widget maths were not recalculated. |
| Projects | PARTIAL | `/projects` opened the Planning Board with the sidebar. Card text: `G35S-1 Designer Admin User 0% Complete Q 320h / A 0h`. No customer or surfacer on the card. Projects List contained the record. On-hold and archived rows were not opened. |
| Wall Monitor | PASS | `/planning-board` showed LIVE, Home, and Sign out, with no Engineering Operations sidebar. Empty Team was hidden in the UI. API still returned the empty placeholder. |
| Sales | PARTIAL | `/sales/customers` loaded. `GET /api/v1/sales/customers` returned 200. An empty create returned 422. Search, owner assignment, and contact edit were not re-clicked. |
| Finance | PARTIAL | `/finance` showed Analytics and Predictive Intelligence as children. `GET /api/v1/finance/dashboard` returned 200 in 115 ms. Quote, invoice, and FX screens were not opened. |
| Analytics | PARTIAL | `/analytics` loaded and showed “Existing reports, grouped”. Charts, filters, and export were not exercised. |
| Predictive Intelligence | PARTIAL | `/predictive` loaded and the visible text included forecast completion. Inputs and error states were not exercised. `tests/test_predictive.py` is part of the passing suite. |
| HR | PARTIAL | `/hr` showed HR Dashboard. Employee, attendance, and review workflows were not opened. |
| IT | PARTIAL | `/it` showed IT Dashboard. Asset assignment and import were not opened. |
| Timesheets | PARTIAL | `/timesheets` loaded. Entry, approval, and hour posting were not clicked. |
| Admin | PARTIAL | `/admin/dashboard` showed System Administration. User create, roles, and backup screens were not opened. |
| Performance, skills, organization, help desk, workforce, calendar, reports, management, assistant | NOT VERIFIED | Routes exist. They were not opened. |
| QA | NOT IMPLEMENTED | No route or checklist module. |
| MDES | NOT IMPLEMENTED | No route or estimate module. |

## UI/UX

Projects still matches the Gate 35S card rules. After the hours fix, Actual on the card is the approved-timesheet total, so the synthetic project with no timesheets shows `A 0h` while Quoted stays `320h`. That matches the project workspace, which already used `calculate_hours`.

Checked widths: 1280×800 on `/projects` (sidebar visible, no horizontal overflow) and 1920×1080 on `/planning-board` (no global sidebar, no horizontal overflow). Keyboard focus was not measured. Phone width was not measured.

## API and backend

Disposable API `127.0.0.1:8102`.

| Check | Result |
| --- | --- |
| `GET /api/v1/projects` with no token | 401 |
| Login with an unknown user | 401, “Incorrect email or password” |
| `GET /api/v1/projects?limit=20` | 200, 89 ms |
| `GET /api/v1/ai/executive-wall` | 200, 76 ms. Card `G35S-1` quoted 320, actual 0, designer Admin User |
| `GET /api/v1/sales/customers?limit=20` | 200, 47 ms |
| `GET /api/v1/finance/dashboard` | 200, 115 ms |
| Unknown project id | 404 |
| `POST /api/v1/sales/customers` with `{}` | 422 |

Full suite, disposable file `protrack_gate36_full.db`, `PROTRACK_FX_LIVE=0`, PostgreSQL env unset:

**1573 passed, 17 skipped, 0 failed**, 9621 warnings, 3805.13 s.

Skip reasons were not printed in quiet mode. The environment matches Gate 35, where the skips were PostgreSQL lab tests plus one machine-specific quote PDF skip. This run does not add a new pass for PostgreSQL.

Frontend ESLint: **157 errors, 57 warnings**, exit 1. Frontend production build was not re-run. The only code change in this gate is Python.

## Cross-module

Confirmed and fixed: the planning board read `Project.actual_hours`, while project detail uses approved timesheet hours (`app/services/actual_hours.py`, `batch_calculate_hours`). The board now uses the official total for team cards and attention cards. Quoted hours remain `Project.quoted_hours`.

Not retested in the browser: customer-to-project links, quote-to-invoice, employee-to-asset, and deletion restrictions. Those areas have automated tests inside the 1573, which is not a substitute for a clicked workflow.

## Performance

Conditions: local disposable SQLite, one project, one customer, Admin session, no production load.

| Action | Time |
| --- | --- |
| Projects list API | 89 ms |
| Executive wall API | 76 ms |
| Customer directory API | 47 ms |
| Finance dashboard API | 115 ms |
| Full pytest | 63 min 25 s |

No performance target is claimed. Dashboard and Planning Board UI times were not separated from route-transition waits of about 900 ms.

## Browser

Chrome via the IDE browser. Desktop widths 1280 and 1920 as above. One synthetic customer named Hidden Customer and tool `G35S-1`. No production data.

## Release blockers still open

1. HEAD `29b9d79` imports `app.api.v1.sales_opportunities`, and that module is still untracked. A clean checkout cannot start. This working tree can.
2. PostgreSQL is not installed or listening locally. Alembic was not applied. No backup or restore rehearsal was run.
3. ESLint fails with 157 errors.
4. Two contact stores remain (`contacts` and `sales_contacts`). `sales_account_activities.opportunity_id` is added without a foreign key (`app/db/phase121_sales_opportunity_schema_sync.py`).
5. QA and MDES are not in the product, so those acceptance areas cannot pass.

## Counts for this gate

- Modules with a recorded result: 13 opened or classified, plus 9 existing routes left NOT VERIFIED.
- Automated tests executed: 1573 passed, 17 skipped, 0 failed.
- Manual API and browser checks executed: 26. Passed 24. Not implemented 2 (`/qa`, `/mdes`). Failed 0 among those 26.
- ESLint quality gate: failed.
- PostgreSQL: not verified.

The major release is not ready.
