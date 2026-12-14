# ProTrack Gate 33R — Sales Completion

**Sales status: PARTIAL**

Gate 33 was interrupted before any Sales code or either required report existed. This pass started from the current tree, made a small directory correction, and ran fresh tests. It did not stage, commit, push, or deploy.

## 1. Starting and ending repository state

| Item | Start | End |
| --- | --- | --- |
| Root | `C:\Users\anumoh\Documents\Coding\ProTrack` | Same |
| Branch | `rca/shared-regression-recovery` | Same |
| HEAD | `21bc91599149d6eca52f4f92237b11d834eef996` | Same |
| Subject | Show the planning board in the pearl shell and group Finance analytics. | Same |
| Index | Empty | Empty |

Gate 34’s count (22 tracked modifications, 15 untracked files) matched the tree at the start of this pass. This pass edited four existing files and added two reports. Those reports are untracked. No other pre-existing change was discarded.

## 2. Work recovered from the interrupted gate

The interrupted Gate 33 had inspected routes and the directory service and had not changed code. What was already true, and was not rebuilt:

- Sales landing is Customers at `/sales/customers`.
- `/sales/pipeline`, `/sales/contacts`, `/sales/portfolio`, `/sales/work-queue`, and the matching admin shortcuts redirect to Customers.
- The directory uses the canonical `customers` table. Every row is classified `existing`. Active customers sort before inactive customers.
- Search already covered company, code, website, city, state, country, contact name, and contact email.
- Filters already covered status, country, state, activity, and missing website, LinkedIn, or primary contact.
- The API already accepted `owner_user_id`, `since_from`, and `since_to`. The page did not send the date range.
- Website and LinkedIn normalization, duplicate names, contact add, make-primary, deactivate, notes, and view-only 403 were already covered by `tests/test_sales_customer_directory.py`.
- Phase 31 browser evidence applies to a dirty tree at `42d2d6a`, not to `21bc915`. It was not reused as proof for this HEAD.

## 3. Changes implemented

| Path | Change |
| --- | --- |
| `app/services/sales_customer_directory_service.py` | Exact customer-id search. Invalid owner ids and customer-since dates return a validation error instead of an unhandled exception. |
| `frontend/src/pages/admin/SalesCustomersPage.tsx` | Customer-since from/to filters are sent to the existing API and can be cleared. |
| `frontend/src/components/sales/SalesWorkspaceHeader.tsx` | Subtitle no longer advertises a pipeline. The header is used by the admin customer page and by screens that are not in the Sales menu. |
| `tests/test_sales_customer_directory.py` | Covers id search, the since window, and a bad owner id. |

No customer, contact, project, note, or opportunity row was deleted. No migration was added. `PROTRACK_PHASE4` was not changed.

## 4. Sales functionality verified on this pass

Fresh API tests on `C:\Users\anumoh\AppData\Local\Temp\protrack_gate33r_sales.db` confirmed the existing directory behaviour plus the new checks:

- Existing classification and active-before-inactive order.
- Search by website, contact name, and customer id.
- Customer-since window includes a dated customer and excludes it outside the window.
- Missing LinkedIn filter, pagination without repeated rows.
- Duplicate name is HTTP 422.
- Contact add, primary change, and deactivate.
- Note create and owner-change note.
- A user with only `view_sales_profile` can list and cannot create. A user with no sales view permission receives HTTP 403.
- An invalid `owner_user_id` is HTTP 422.

Company website and LinkedIn normalization, including rejection of a `javascript:` link, remains in the same test file and passed again.

The customer-since controls are on the directory page. They were not clicked in a browser in this pass.

## 5. Required opportunity module dependencies

HEAD `21bc915` imports modules that are still untracked. They are required. They were not deleted and were not mounted as a Sales screen.

Required for startup and the committed account summary:

- `app/models/sales_opportunity.py`
- `app/db/phase121_sales_opportunity_schema_sync.py`
- `app/services/sales_opportunity_service.py`
- `app/api/v1/sales_opportunities.py`
- `frontend/src/api/salesOpportunities.ts`

Required with those modules because the working tree already references them:

- `app/core/access_control.py`
- `frontend/src/config/accessControl.ts`
- `app/models/sales.py`
- `app/services/master_data_delete_service.py`
- `app/services/sales_work_queue_service.py`
- `app/services/sales_work_service.py`
- `frontend/src/api/salesWorkQueue.ts`
- `frontend/src/components/customers/CustomerSalesSection.tsx`
- `tests/test_sales_opportunities.py`

The customer directory service does not import the opportunity service. The directory still works if those files are absent only until the process imports `app.main` or `app.api.v1.api`, which do import them. A clean checkout of `21bc915` cannot start.

Not required for the directory or for startup:

- `frontend/src/pages/admin/SalesPipelinePage.tsx`
- `frontend/src/components/sales/OpportunityLookupField.tsx`

`/sales/pipeline` in HEAD redirects to `/sales/customers`. Those two files are not imported by HEAD. They were left on disk and were not added to navigation.

## 6. Pipeline screen disposition

The pipeline screen stays out of the Sales menu. This pass did not register it. The only user-visible copy change is the workspace subtitle, which now describes customers rather than a pipeline.

## 7. Permissions and data integrity

- View permission gates the directory list and detail.
- Create, contact changes, and notes keep their existing special-permission checks.
- Duplicate company names are rejected server-side.
- This pass did not add a delete endpoint and did not delete customers.
- Linked projects, contacts, and notes are still returned by the customer detail payload. The directory test still reads project `T-100` for the seeded customer.
- The uncommitted opportunity count on customer delete was not changed here. It remains a separate working-tree change.

## 8. Fresh test and build results

Command:

`python -m pytest tests/test_sales_customer_directory.py tests/test_sales_opportunities.py -q --tb=line`

Environment: `PYTHONDONTWRITEBYTECODE=1`, `PROTRACK_FX_LIVE=0`, `DATABASE_URL` pointed at `protrack_gate33r_sales.db` under the user temp directory. That file is not `protrack.db`.

Result: **14 passed**, 92 warnings, 39.97s, exit code **0**. The warnings are existing deprecations. The directory file is 4 tests. The opportunity file accounts for the rest. Both ran against this working tree, not against an older commit.

`npx tsc -b --pretty false` in `frontend`: exit code **0**.

`npm run build` in `frontend`: exit code **0**, built in 1.13s. npm printed `Unknown env config "devdir"`. The build printed the existing MUI `isFirefox` / `isJSDOM` warnings and the existing chunk-size warning.

Browser workflow was not repeated on `21bc915`. Phase 31’s browser notes remain evidence for the older dirty tree only.

## 9. Outstanding defects and limitations

- Columns still cannot be dragged. Show, hide, and reset remain.
- Owner filter is API-only. The page does not offer an owner picker. Invalid owner ids now fail with HTTP 422.
- Contact editing in the drawer is still add, make primary, and remove. The API accepts field updates; the page does not expose them.
- Customer-since filtering uses the stored `customer_since` value. Rows with an empty stored date are outside a since window even if the list shows a created date.
- A clean checkout cannot import the opportunity modules until those untracked files are committed.
- PostgreSQL was not used. No migration was applied.
- This is not a production-ready Sales sign-off.
