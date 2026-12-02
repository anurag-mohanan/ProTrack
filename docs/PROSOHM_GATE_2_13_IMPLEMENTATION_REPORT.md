# ProTrack Gate 2.13 — Controlled remediation implementation

Date: 2 December 2026. The approved behavior is in the working tree. Nothing was staged, committed, or pushed.

## 1. Verdict

**PASS** for the approved behavior and the targeted tests.

The working tree still contains the excluded edits. They were already present and were not added by this gate. They must not be staged with the approved files.

## 2. What was implemented

The finance ledger, the active-only customer list, `include_inactive`, the Archived control, and the customer delete blockers were already unstaged. This gate did not rewrite them. It added the missing tests.

### Finance

`quote_ledger_inr` in `app/services/finance/fy_turnover_service.py` returns `None` for `awarded_inr` and `outstanding_inr` when no locked rate exists, and sets `totals_status` to `incomplete`. `build_fy_turnover_control` skips that quote before adding turnover, cash, or outstanding. `app/services/management/business.py` drops excluded ledgers and skips `None` awards and outstanding amounts. The cockpit note counts how many quotes were left out.

Finance panel files were not edited in this gate. Their existing unstaged status labels remain excluded.

### Customer listing

`CRUDCustomer._apply_filters` in `app/crud/customer.py` defaults to active customers. An explicit `is_active` value is honored. `include_inactive=true` keeps both.

`CustomerFilters.include_inactive` in `app/api/v1/router_factory.py` is the field that accepts that query parameter. The same file still has the excluded HTTP 409 handler in a separate hunk.

`CustomersPage.tsx` has the Accounts control, defaulting to Active and sending `is_active=false` only for Archived. The sales header in that file was not added by this gate and remains excluded.

The sales portfolio filter was not changed by this gate and remains excluded.

### Customer deletion

`check_customer_delete` refuses the delete when any counted relationship exists. `ensure_can_delete` then raises, and the existing factory path returns HTTP 422. The generic 409 handler was not used for these tests and was not added by this gate.

A customer with none of these relationships still deletes. `test_archive_leaves_the_default_list_and_stays_searchable` restores a customer and expects HTTP 204. That test passed.

## 3. Additional delete blockers

Each row is a real foreign key to `customers.id`. “Database refuses” means the foreign key has no `ON DELETE CASCADE`, so the database rejects the customer delete. “Would erase the row” means the foreign key is `ON DELETE CASCADE`, so a successful customer delete would remove that history. The checker blocks both.

| Blocker text | Relationship | Constraint | Test |
|---|---|---|---|
| sales profile | `customer_sales_profiles.customer_id` | Cascade. Deleting the customer would erase the profile. | `test_delete_is_blocked_when_a_sales_profile_or_quote_exists` |
| finance quote | `quotes.customer_id` | Database refuses. | Same test |
| child customer | `customers.parent_customer_id` | Database refuses. | `test_child_customer_blocks_delete` |
| end customer | `projects.end_customer_id` | Database refuses. | `test_end_customer_project_blocks_delete` |
| sales contact | `sales_contacts.customer_id` | Cascade. Deleting the customer would erase the contact. | `test_sales_contact_blocks_delete` |
| sales activity | `sales_account_activities.customer_id` | Cascade. Deleting the customer would erase the activity. | `test_sales_activity_blocks_delete` |
| sales note | `sales_account_notes.customer_id` | Cascade. Deleting the customer would erase the note. | `test_sales_note_blocks_delete` |
| sales contact note | `sales_contact_notes.customer_id` | Database refuses. | `test_sales_contact_note_blocks_delete` |
| sales bulk-change | `sales_bulk_operation_items.customer_id` | Database refuses. | `test_sales_bulk_change_blocks_delete` |

Projects, contacts, templates, and timesheet entries were already blockers on the commit. They were not part of this expansion.

## 4. Tests

Process database: a temporary SQLite file, not `protrack.db`. `PROTRACK_FX_LIVE=0` for that process only. `PROTRACK_PHASE4` was not changed.

Command:

`python -m pytest tests/test_customer_lifecycle.py tests/test_finance_currency_rollup.py -q --tb=line`

Result: **12 passed, 0 failed, 31.43s, exit 0.**

The new cockpit and FY test is `test_unconverted_quote_is_omitted_from_fy_and_cockpit_totals`. It creates one USD quote with no locked rate and an invoice, then checks that FY outstanding and FYTD turnover do not change, the excluded count increases by one, and a cockpit filtered to that customer has `quotes_in_scope == 0` and the exclusion note.

The full suite was not run. The working tree still contains the excluded 409 handler, portfolio filter, finance status labels, and sales header, so a full run would not be an isolated test of this scope. It would also use the same temporary-database method, which is safe for `protrack.db`, but it would not separate the excluded edits.

## 5. Exclusions verified

These unstaged edits remain and were not part of the tests’ required path:

- `router_factory.py`: `IntegrityError` import and HTTP 409 around `crud.delete`. Separate hunks from `include_inactive`.
- `CustomersPage.tsx`: `SalesWorkspaceHeader`. Separate hunks from the Accounts control.
- `app/services/sales_allocation_service.py`: portfolio active-only query.
- `app/services/finance/dashboard_service.py` and `receivables_service.py`: `totals_status` labels only.
- Finance panel components: not edited in this gate; any earlier unstaged label edits remain.

No production database was opened. Nothing was staged.

## 6. Files touched by this gate

- `tests/test_customer_lifecycle.py` — one assertion helper and seven blocker tests.
- `tests/test_finance_currency_rollup.py` — the FY and cockpit omission test.

The behavior files listed above were already dirty and were left as they were.

## 7. Remaining risks

- Staging `router_factory.py` or `CustomersPage.tsx` as whole files would take the excluded 409 handler and the sales header. Only the `include_inactive` hunk and the Accounts hunks belong in the approved scope.
- Cascade blockers stop a delete that the database would otherwise complete by deleting the related rows. That is intentional preservation, not a database error.
- A foreign key the checker still does not name can still raise an integrity error. The 409 handler that would catch it stays excluded.
- The full suite on this mixed tree was not repeated.

## 8. Stop

No commit or push is authorized. This report is unstaged.
