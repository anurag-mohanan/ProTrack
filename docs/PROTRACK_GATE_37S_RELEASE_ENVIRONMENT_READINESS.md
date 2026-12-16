# Gate 37S release environment readiness

Status: **BLOCKED**.

This gate prepared the source manifest and the external requirements. It did not validate PostgreSQL, and it did not obtain an independent QA sign-off. It does not authorize a production release.

## Repository state

| Check | Requested | Verified |
| --- | --- | --- |
| Branch | `cursor/customer-directory-search` | `cursor/customer-directory-search-since` |
| HEAD | `8ae36cb366c16fa7c62ef01a4b196f7529499d2e` | `04109e530cb599b87a39485aebca7e0fbb8a7335` |
| Parent | `c8d94048965065c56f236f4098895edd82453193` | `8ae36cb366c16fa7c62ef01a4b196f7529499d2e` |
| Index | Unstated | Empty. Nothing is staged. |
| Remote | Unstated | `origin/cursor/customer-directory-search-since` matches HEAD. |

`04109e5` records the Gate 37R reports, the defect-register update, and the dashboard donut immutability fix. `8ae36cb` is its parent. The profile hooks correction is in that parent.

The permission export is still uncommitted. Each of these files has four added lines:

- `app/core/access_control.py`: constant, `ALL_SPECIAL_PERMISSIONS`, Director of Sales default, and `resolve_user_special_permissions`.
- `frontend/src/config/accessControl.ts`: export, permission-key union, `ALL_SPECIAL_PERMISSIONS`, and label.

The value is `export_sales_opportunities`.

## Source manifest result

A clean checkout of `04109e5` cannot start. Import raised:

`ImportError: cannot import name 'sales_opportunities'`

The isolated checkout is `C:\Users\anumoh\AppData\Local\Temp\protrack-gate37s-checkout`, detached at `04109e5`. After the files below were copied in, `import app.main` printed `import-ok`. Uvicorn on `127.0.0.1:8110` with a new SQLite file returned HTTP 200 from `/health` (`database: ok`, version `1.0.0`, release `RC5`). `npm ci` installed 281 packages. `npm run build` exited 0 in 805 ms. The listener was then stopped. `PROTRACK_PHASE4` was not set.

### Already committed, and required

These tracked files import the missing pieces. They are in HEAD.

- `app/api/v1/api.py` includes `sales_opportunities.router`.
- `app/main.py` calls `ensure_phase121_sales_opportunity_foundation`.
- `frontend/src/utils/permissions.ts` imports `SPECIAL_EXPORT_SALES_OPPORTUNITIES`.
- `frontend/src/components/customers/OpportunityAccountSummary.tsx` imports `frontend/src/api/salesOpportunities.ts`.

The rest of the committed application is also part of the checkout. The four paths above are why a bare HEAD fails.

### Required untracked source

- `app/api/v1/sales_opportunities.py`
- `app/db/phase121_sales_opportunity_schema_sync.py`
- `app/models/sales_opportunity.py`
- `app/services/sales_opportunity_service.py`
- `frontend/src/api/salesOpportunities.ts`

### Required modified tracked files

- `app/core/access_control.py`
- `frontend/src/config/accessControl.ts`

No other dirty tracked file was required for this import, health check, or frontend build.

### Test-only, not required to boot

- `tests/test_sales_opportunities.py`

### Present, and excluded from the boot manifest

- `frontend/src/pages/admin/SalesPipelinePage.tsx`
- `frontend/src/components/sales/OpportunityLookupField.tsx`

Nothing in the committed router imports those two files. They stay out of the release manifest.

Also excluded from the manifest, and left untouched:

- Finance service and panel edits, the restored currency-rollup test, `router_factory.py`, `sales.py`, sales work-queue files, `CustomerSalesSection.tsx`, and `sales_allocation_service.py`.
- Generated or local files: `app/api/v1/__pycache__/router_factory.cpython-313.pyc`, `data/health_history.json`, `sync.ffs_db`, `docs/IT_IMPORT_RESULT.md`.
- Older untracked reports under `docs/PROSOHM_*` and `docs/PROTRACK_GATE_34_RELEASE_FREEZE_REPORT.md`.

HEAD alone is not independently reproducible. The manifest above is.

## PostgreSQL

Result: **BLOCKED**. Validation did not run.

| Probe | Result |
| --- | --- |
| `127.0.0.1:5432` | Closed |
| `127.0.0.1:54329` | Closed |
| `psql` | Not on PATH |
| `pg_dump` | Not on PATH |
| `docker` | Not on PATH |
| `PROTRACK_PHASE4` | Unset |

Nothing was installed. Production was not contacted. No migration ran.

### Provisioning specification

The release infrastructure owner has to supply this before Gate 37 can resume. No person has accepted the assignment.

| Item | Requirement |
| --- | --- |
| Version | The repository does not pin a PostgreSQL major. Use a current supported major that provides `UUID` and row-level security. |
| Host | `127.0.0.1` or `localhost` only. |
| Port | `54329`, matching `tests/pg_phase4_support.py`. Do not use a production port. |
| Database | A new disposable database. The existing helper allowlist is only `protrack_phase4` and `protrack_test`. `protrack_empty`, `postgres`, `template0`, and `template1` are protected. Do not point this at a database that already holds company data. |
| Roles | `protrack_bootstrap` can create the database. `protrack_migrator` owns the schema and runs Alembic. `protrack_app` can connect and receives the runtime grants from revision `001`. |
| Credentials | Local lab credentials only. Do not copy production passwords into the lab helper. |
| Network | Loopback. No route to the production host. |
| Extensions | None. Alembic revisions `001` through `006` do not run `CREATE EXTENSION`. Revision `001` creates `public.protrack_active_tenant()` and row-level security policies. |
| Connection string | `postgresql+psycopg2://USER:PASSWORD@127.0.0.1:54329/DATABASE` |
| Driver | `psycopg2-binary` 2.9, already in `requirements.txt`. |
| Migrations | `alembic upgrade head` as the migrator, on the empty database only. Head is `006_operational_evidence`. Downgrade is refused. |
| Flag | Do not set `PROTRACK_PHASE4` until the release owner authorizes that process. The helper accepts only `migrate-lab`. |
| Test data | Synthetic rows only. Do not restore a customer backup into this lab. |
| Backup tools | Install `pg_dump` and `pg_restore` with the same major as the server. A SQLite copy is not this evidence. |

Opportunity tables are created by `ensure_phase121_sales_opportunity_foundation` at application startup. That step is separate from the Alembic chain. A PostgreSQL run has to include both, and this gate did not execute either.

## Independent tester

The nine-scenario package is written. No second tester is assigned. QA-001 stays open.

## ESLint

Reproduced on this working tree: 155 errors, 57 warnings, 110 files, exit 1. The remediation plan is a separate report. No lint rule was disabled and no frontend file was edited in this gate.

## Safety confirmation

No staging, commit, push, merge, tag, or deployment. No reset, clean, stash, or discard. No production database access. No migration. No data deletion. No software installation. `PROTRACK_PHASE4` was not modified. The pre-existing working tree was preserved. The disposable checkout remains at the temp path above.
