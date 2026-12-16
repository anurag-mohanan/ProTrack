# Gate 37 stabilization report

Overall status: **NOT READY**. PostgreSQL is blocked, backup rehearsal covers SQLite only, and the Planning Board correction does not have independent human approval.

## Baseline

Verified in this gate, not taken from Gate 36:

- Repository: `C:\Users\anumoh\Documents\Coding\ProTrack`
- Branch: `cursor/customer-directory-search-since`
- HEAD: `c8d94048965065c56f236f4098895edd82453193`
- Parent: `29b9d79bad64969fb1d835048469435250a0fb3e`
- Subject: Simplify planning-board cards and show official actual hours.
- The Q vs A correction is in HEAD, in `app/services/ai/modules/executive_wall.py`. It is not only a working-tree edit.
- Index was empty at the start and end of this gate.
- An earlier authorized push of `c8d9404` had already completed before this gate. This gate did not stage, commit, or push.

Uncommitted files that this gate did not create, and did not discard, remain. This gate’s only application edit is `frontend/src/pages/UserProfilePage.tsx`.

## Workstreams

| Workstream | Status | Result |
| --- | --- | --- |
| A. Source manifest | PASS for the documented manifest. FAIL for HEAD alone. | Clean HEAD cannot import or build. The manifest below can. |
| B. PostgreSQL | BLOCKED | No safe local PostgreSQL server. See the PostgreSQL report. |
| C. Backup and restore | PASS for disposable SQLite. NOT VERIFIED for PostgreSQL. | Counts matched and the restored API returned HTTP 200. |
| D. Planning Board hours | NOT VERIFIED as independent approval. Calculation cases passed. | Nine cases plus an approval-status change. Same session that wrote the fix. |
| E. ESLint | PARTIAL | 157 errors and 57 warnings reproduced. One hooks violation fixed. Residual debt remains. |
| F. Relationships | PASS as a plan. NOT APPROVED. | No merge and no migration. |
| G. Unopened routes | PARTIAL | All nine routes rendered for Admin. Workflows and other roles were not completed. |

## Workstream A manifest

Required for a bootable checkout of `c8d9404`:

| File | Why | In HEAD |
| --- | --- | --- |
| `app/api/v1/sales_opportunities.py` | Imported by `app/api/v1/api.py` | No |
| `app/db/phase121_sales_opportunity_schema_sync.py` | Called from `app/main.py` | No |
| `app/models/sales_opportunity.py` | Imported by the phase sync and service | No |
| `app/services/sales_opportunity_service.py` | Imported by the opportunity router | No |
| `frontend/src/api/salesOpportunities.ts` | Imported by committed `OpportunityAccountSummary.tsx` | No |
| `app/core/access_control.py` delta | Defines `SPECIAL_EXPORT_SALES_OPPORTUNITIES`, which the router imports | No. Four added lines are uncommitted. |
| `frontend/src/config/accessControl.ts` delta | Exports the same constant, which committed `permissions.ts` imports | No. Four added lines are uncommitted. |

Not required to boot, and not copied into the checkout:

- `tests/test_sales_opportunities.py`
- `frontend/src/pages/admin/SalesPipelinePage.tsx`
- `frontend/src/components/sales/OpportunityLookupField.tsx`

`SalesPipelinePage` is not imported by `frontend/src/App.tsx`. `/sales/pipeline` still redirects to `/sales/customers`.

Evidence:

1. Detached worktree `C:\Users\anumoh\AppData\Local\Temp\protrack-gate37-checkout` at `c8d9404`.
2. `import app.main` failed: `cannot import name 'sales_opportunities'`.
3. After the Python modules were copied, import failed again: `cannot import name 'SPECIAL_EXPORT_SALES_OPPORTUNITIES'`.
4. After the access-control delta was copied, import printed `import-ok`.
5. Uvicorn on `127.0.0.1:8104` logged startup complete. `GET /health` returned 200.
6. `npm ci` added 281 packages. `npm run build` failed on HEAD’s frontend: `permissions.ts` has no exported `SPECIAL_EXPORT_SALES_OPPORTUNITIES`.
7. After that uncommitted export was copied, `npm run build` exited 0 and finished in 819 ms.

## Workstream E

Before the profile fix: 157 errors, 57 warnings, 111 files, exit 1.

| Rule | Count |
| --- | --- |
| `react-hooks/set-state-in-effect` | 90 errors |
| `react-hooks/exhaustive-deps` | 57 warnings |
| `react-refresh/only-export-components` | 36 errors |
| `react-hooks/refs` | 9 errors |
| `@typescript-eslint/no-unused-vars` | 7 errors |
| `react-hooks/preserve-manual-memoization` | 7 errors |
| `no-useless-assignment` | 3 errors |
| `react-hooks/static-components` | 2 errors |
| `preserve-caught-error` | 1 error |
| `react-hooks/immutability` | 1 error |
| `react-hooks/rules-of-hooks` | 1 error |

The rules-of-hooks error was a real defect: `useMemo` ran only after an early return in `UserProfilePage.tsx`. It was moved above that return. A file retest no longer reports `rules-of-hooks`. One existing `set-state-in-effect` remains in that file. The full lint command was not repeated, so the residual inventory is 156 errors and 57 warnings by subtraction of that one error.

`PlanningBoardPage.tsx` still has the pre-existing export and effect warnings. They were not introduced as new formula bugs. No rules were disabled.

Release impact of the residual debt: the production build succeeds. The remaining messages are hook and refresh lint, not a demonstrated runtime outage. They are not accepted by the release owner.

## Workstream F

`contacts` is the project-delivery person on a customer (`app/models/models.py`, `customer_id` cascade, project customer contact). `sales_contacts` is the commercial person used by opportunities (`primary_contact_id`) and sales activities (`contact_id`). They are separate domains with overlapping fields, not two names for one table. Do not merge or rename them here.

Recommended later migration, not authorized now:

1. Keep both tables.
2. Add an optional link from `sales_contacts` to `contacts` only if the business decides a delivery contact and a commercial contact are the same person.
3. Copy nothing automatically. A person can exist in only one domain.
4. Do not drop either table.

`SalesAccountActivity.opportunity_id` is declared as a foreign key only in the uncommitted model. `phase121` adds a nullable column and does not add the constraint. Expected parent is `sales_opportunities.id`. Orphan behaviour is “any uuid is accepted” until a constraint exists. Disposable databases created by `create_all` from the dirty model would enforce the model FK; an upgraded existing database that only ran phase 121 would not.

Recommended migration, not written and not applied:

- Check for values that do not match `sales_opportunities.id`.
- Add a nullable foreign key with `ON DELETE SET NULL`.
- Rollback drops that constraint only.
- This needs a separate authorization. `PROTRACK_PHASE4` was not set.

## Workstream G

Admin session, disposable data, 1440×900. `/workforce` redirects to `/workload`.

| Route | Status | What rendered |
| --- | --- | --- |
| `/performance` | PARTIAL | Performance landing, reviews, and skills links. No review was opened. |
| `/skills` | PARTIAL | Skills matrix, gaps, plans, and candidate finder. No skill was saved. |
| `/organization` | PARTIAL | Chart with 6 departments. No drag transfer was performed. |
| `/help-desk` | PARTIAL | Empty queue, filters, and New ticket. No ticket was created. |
| `/workforce` → `/workload` | PARTIAL | Empty workload state. No assignment was made. |
| `/calendar` | PARTIAL | Calendar showed synthetic tool `G35S-1`. |
| `/reports` | PARTIAL | Report list rendered. No report was run. |
| `/management` | PARTIAL | FY 2026-27 cockpit shell rendered. Totals were not recalculated. |
| `/assistant` | PARTIAL | Page rendered. Text said no AI provider is configured, so free-text answers are unavailable. |
| `/qa`, `/mdes` | NOT IMPLEMENTED | Missing-page message. |

Non-admin roles were not signed in.

## Outstanding blockers

- Manifest files are still uncommitted, so a clean checkout of HEAD is not a release candidate.
- PostgreSQL validation and PostgreSQL backup are blocked.
- ESLint residual debt is not accepted.
- Contact and foreign-key plans are not approved.
- QA-001 has no independent approval.
- QA and MDES do not exist.
