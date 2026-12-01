# Stage 1 customer lifecycle implementation report

Date: 1 December 2026. Environment: developer workspace and isolated pytest database. No customer on `protrack.db` was archived, deleted, or merged. Production was not validated.

Status: **PASS**

## Existing problems verified

`Customer.is_active=false` is the archive flag. `CRUDCustomer._apply_filters` previously applied `is_active` only when the caller sent it. `CustomersPage` did not send it, so an archived customer remained in the default grid and in the paged API result.

`check_customer_delete` blocked on active projects, engineering contacts, project templates, and timesheet entries. A sales profile or a finance quote did not block the check. A foreign-key failure on delete could surface as a database error.

`protrack.db` has 971 customers, all active, and 457 sales profiles. There was no archived row to inspect in that file. The list defect is in the query, and the tests below reproduce it.

## Dependency map

Hard delete is blocked when any of these exist:

- Active projects where the customer is the customer.
- Active projects where the customer is the end customer.
- Child customers.
- Engineering contacts.
- Project templates.
- Timesheet entries.
- Sales profile.
- Sales contacts.
- Sales activities.
- Sales account notes.
- Sales contact notes.
- Sales bulk-change items.
- Finance quotes, which also cover their invoice and payment lines.

If any blocker is present, the response adds that archive keeps the history and delete is only for a customer with no linked records. Delete does not remove those linked rows.

## Archive behaviour

Archive remains `PATCH` with `is_active=false`. It does not delete the customer, its projects, timesheets, documents, or finance rows. `PATCH` with `is_active=true` restores the customer to the default list. That restore path already existed and is covered by the test.

## List query changes

`GET /api/v1/customers` now returns active rows when `is_active` is omitted. `is_active=false` returns archived rows. `include_inactive=true` returns both. Search is applied after that status filter. Pagination uses the same filtered query, so the page and the count describe the same set.

`CustomersPage` has an Accounts control. Active is the default and sends no status, which the API treats as active. Archived sends `is_active=false`. The portfolio allocation candidate query also requires an active customer, so an archived account is not offered as an active sales account. The work queue was left unchanged so an existing follow-up does not disappear.

## Delete validation

`DELETE /api/v1/customers/{id}` still requires Admin. A designer request returns 403. A customer with a sales profile returns 422 and is not removed. A customer with a finance quote and no project returns `can_delete=false` and names the finance quote. A customer with no linked rows can still be deleted by an admin. An unexpected integrity error on any master-data delete in this router returns HTTP 409 and tells the user to archive the record.

## Permissions and audit

Admin remains required for delete and for customer write. Sales readers can still list customers. No permission was widened.

A successful hard delete still calls `log_record_deleted`. Archive uses the existing customer update and does not add a new audit event.

## Tests

`tests/test_customer_lifecycle.py` plus the sales regression files:

- Default list contains the new active customer.
- After archive, search on the default list does not return it.
- Search with `is_active=false` does return it.
- Restore puts it back on the default list.
- Designer delete returns 403.
- Admin delete of the unlinked customer returns 204 and the row is gone.
- A sales profile blocks delete and the row remains.
- A finance quote blocks the delete check.
- `tests/test_sales_allocation.py`, `tests/test_sales_profile.py`, and `tests/test_sales_queues.py`, run with the two Stage 1 test modules: **10 passed**.

The customer cases are inside the earlier **13 passed** run of `test_finance_currency_rollup.py`, `test_customer_lifecycle.py`, `test_finance_fy_turnover.py`, `test_finance_kpi_base_inr.py`, and `test_receivables_project_description.py`.

## Risks and remaining limitations

The browser was open on `http://localhost:5173/login`. The Accounts control was not clicked, because no login was performed. The API tests are the evidence for the list and delete behaviour.

The work queue can still show a follow-up for a customer that is later archived. Import and exception review were not changed. The 216 open sales exceptions and the customers without a sales profile were left as they are.

The running API on port 8000 was not reloaded, and the server frontend was not published.

## Result

**PASS** for archive visibility, archived retrieval, dependency checks, and the permission tests above. The on-screen control was not exercised in a logged-in browser. No production customer data was changed.
