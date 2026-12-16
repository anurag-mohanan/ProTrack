# Gate 37R final stabilization

Status: **BLOCKED**. PostgreSQL is unavailable, and the Planning Board correction has no independent tester.

## Baseline

Verified this gate:

- Branch: `cursor/customer-directory-search-since`
- HEAD: `8ae36cb366c16fa7c62ef01a4b196f7529499d2e`
- Parent: `c8d94048965065c56f236f4098895edd82453193`
- The stated baseline `c8d9404` is the parent. The profile-hook fix is already in HEAD.
- Index was empty. This gate did not stage, commit, push, or deploy.
- `PROTRACK_PHASE4` was not set.

## Source manifest

Clean `8ae36cb` is not reproducible.

`import app.main` in a detached worktree failed with `cannot import name 'sales_opportunities'`.

The checkout that did start used these additions:

| File | Class |
| --- | --- |
| `app/api/v1/sales_opportunities.py` | Required, untracked |
| `app/db/phase121_sales_opportunity_schema_sync.py` | Required, untracked |
| `app/models/sales_opportunity.py` | Required, untracked |
| `app/services/sales_opportunity_service.py` | Required, untracked |
| `frontend/src/api/salesOpportunities.ts` | Required, untracked |
| `app/core/access_control.py` | Required tracked modification. Adds `SPECIAL_EXPORT_SALES_OPPORTUNITIES`. Four lines. |
| `frontend/src/config/accessControl.ts` | Required tracked modification. Exports the same constant. Four lines. Committed `permissions.ts` already imports it. |

Already committed and required: `app/api/v1/api.py`, `app/main.py`, `frontend/src/utils/permissions.ts`, `frontend/src/components/customers/OpportunityAccountSummary.tsx`, and `frontend/src/pages/UserProfilePage.tsx` (hook order).

Not required to boot, and not copied:

- `tests/test_sales_opportunities.py`
- `frontend/src/pages/admin/SalesPipelinePage.tsx`
- `frontend/src/components/sales/OpportunityLookupField.tsx`
- Finance, sales-model, and work-queue working-tree edits
- `app/api/v1/__pycache__/router_factory.cpython-313.pyc`, `sync.ffs_db`, `data/health_history.json`

Evidence on `C:\Users\anumoh\AppData\Local\Temp\protrack-gate37r-checkout`:

- Import printed `import-ok`.
- `GET http://127.0.0.1:8108/health` returned 200.
- `npm ci` installed 281 packages. `npm run build` exited 0 and finished in 815 ms.

## ESLint

Fresh inventory on the current tree, after the committed profile fix and before the donut edit:

- 156 errors
- 57 warnings
- 111 files
- Exit 1
- `react-hooks/rules-of-hooks`: 0

The remaining immutability error was `offset += length` during render in `DashboardCharts.tsx`. The donut now builds arc geometry without reassigning that variable. ESLint on that file is clean. The full inventory was not rerun, so the residual count is 155 errors and 57 warnings by removal of that one error.

Residual, not accepted:

| Rule | Count before the donut edit | Runtime impact |
| --- | --- | --- |
| `react-hooks/set-state-in-effect` | 90 | Extra render. Not a demonstrated crash. |
| `react-hooks/exhaustive-deps` | 57 warnings | Stale values are possible. Not proven here. |
| `react-refresh/only-export-components` | 36 | Fast refresh only. |
| `react-hooks/refs` | 9 | Ref timing. |
| `react-hooks/preserve-manual-memoization` | 7 | Memo correctness. |
| `@typescript-eslint/no-unused-vars` | 7 | No runtime effect. |
| `no-useless-assignment` | 3 | Dead assignment. |
| `react-hooks/static-components` | 2 | Remount risk. |
| `preserve-caught-error` | 1 | Test helper. Lost error cause. |

No rule was disabled.

## Route workflows

Disposable API on the manifest database. Admin only.

| Route | Result |
| --- | --- |
| Help Desk | PASS for the create path. Unauthenticated queue returned 401. `POST /tickets` returned 201. `GET /tickets/{id}` returned 200. |
| Skills | PARTIAL. Taxonomy has 6 skills. `/skills/me` returned 200. A declaration write was not completed. |
| Organization | PARTIAL. `/teams/organization-chart` returned 200 with departments and teams. No transfer was performed. |
| Workforce | PARTIAL. `/dashboard/workload` returned 200. No assignment was saved. |
| Calendar | PARTIAL. `/calendar/project-timeline` returned 200. |
| Reports | PARTIAL. Catalog and engineering-performance both returned 200. Export was not downloaded. |
| Management | PARTIAL. `/management/cockpit` returned 200. Figures were not reconciled. |
| Performance | PARTIAL. `/hr/reviews/team` returned 200. No review was saved. |
| Assistant | PARTIAL. Status, suggestions, and a new conversation returned 200/201. A question returned HTTP 200 with the message that no AI provider is configured. |
| QA, MDES | NOT IMPLEMENTED. |

## Remaining blockers

- HEAD alone does not boot or build.
- PostgreSQL validation and PostgreSQL backup are blocked.
- QA-001 has no independent approval.
- ESLint residual debt is not accepted.
- Contact and opportunity foreign-key plans are not approved.
