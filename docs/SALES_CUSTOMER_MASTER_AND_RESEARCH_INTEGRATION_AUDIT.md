# Sales, customer master, and research integration audit

Phase A only. No customers were deleted, merged, imported, or edited. No schema change.

## Scope

The commercial account is the `customers` row. Sales classification is `customer_sales_profiles`. Research that was not imported is `sales_import_exceptions` plus `sales_account_sources`. Engineering contacts are `contacts`. Sales people are `sales_contacts`. Finance performance is the quote ledger. Zoho remains the RFQ and quotation system.

## Counts on the developer database

Read-only SQLite `protrack.db`, 1 December 2026. Not the IIS server database.

| Item | Count | Meaning |
| --- | --- | --- |
| Customers | 971 | One master |
| `is_active` true | 971 | |
| `is_active` false | 0 | Archive has not been used, or archived rows were not present |
| Sales profiles | 457 | Classification attached to an existing customer |
| Customers without a profile | 514 | Still listed; grid shows “Not Started” / “Unassigned” |
| Orphan profiles | 0 | |
| Source preservation rows | 216 | Held research evidence |
| Exceptions | 216 | All `OPEN`, `NOT IN APPLICATION` |
| Sales contacts | 0 | |
| Sales activities | 0 | |
| Quotes, revisions, invoice lines, payment lines | 0 | No awarded finance history in this file |

Batches: Phase 16 `92ec7635-20f0-4318-a0ff-e49930a2ea24`, Phase 18 `bdca96ed-37b0-4b09-b60a-b874912494dc`.

## The “14 accounts” report

Not reproduced. The accounts page queries customers without a hard-coded limit of 14. The grid page size default is 25. Nothing in the default filter set restricts the list to active engineering customers only. Possible explanations that were **not** proven: the viewer was on another database, a saved view, or a partially loaded page. Do not plan a repair for a 14-row cap. There is no such cap in this code.

The real gaps are different: 514 customers have no sales profile, and 216 researched companies were deliberately not created as customers.

## Deletion and why a row can remain

Path:

1. Admin row action uses `AdminDeleteButton` (`canDeleteRecords` is admin only).
2. Delete-check calls `check_customer_delete`.
3. Blockers counted: non-deleted projects, engineering contacts, project templates, timesheet entries.
4. Not counted: quotes, invoice lines, payments, sales profiles, sales contacts, sales activities, sales notes, documents.
5. Confirm calls `DELETE /customers/{id}`, which is `CRUDBase.delete`: a hard `db.delete` and commit.
6. Archive calls `PATCH` with `is_active: false` and reloads the list.

The accounts list filter (`CustomersPage` `listFilters`) does **not** send `is_active`. An archived customer stays on screen. That is a verified reason an “archive” looks like a failed delete. Inactive count is currently zero, so this path has not left inactive rows in this database yet.

A hard delete of a customer that has a sales profile depends on whether the database enforces the `customer_sales_profiles.customer_id` foreign key. The application check will say the delete is allowed. If the engine rejects the delete, the row remains and the user sees a failure or a stale grid. This audit did not attempt a delete.

Customers with projects, engineering contacts, templates, or timesheet lines are blocked and should stay blocked. Imported research customers with none of those links look deletable even when sales rows exist.

There is no merge function.

## Duplicate management

Not measured with a name-similarity scan in this phase. A merge, if approved later, must keep one customer id and repoint projects, timesheets, quotes, engineering contacts, sales profiles, sales contacts, and activities. It must not invent a new id. Ambiguous matches stay unmerged.

## Research integration

Do not import the 216 exceptions in bulk. Do not auto-qualify them.

Recommended model, for a later phase:

- Accounts continues to list all 971 customers.
- A “Research held back” view lists the 216 exceptions for users who can view sales, not only users who can configure lookups. Today the link is inside `canConfigureSalesLookups`.
- An authorised user may link an exception to an existing customer or create one customer after confirming it is not a duplicate.
- Source ids, row numbers, and `sales_account_sources` stay intact.
- Creating a profile for a customer that lacks one is optional and is a data write. It is not required to see the account.

## Account-level financial visibility

With zero quotes, every awarded, invoiced, collected, and outstanding figure on this database is zero or absent. When quotes exist, Sales should render `aggregate_customer_financial_summary` and label INR totals, including `unconverted_quote_count`. It should also show active projects from the project table. It should not compute money itself and should not show Zoho RFQs.

Distinguish the labels: awarded, invoiced, collected, outstanding, unbilled. They are different fields on that summary.

## Proposed navigation

Accounts home. Views: list, held research, contacts, work queue. Portfolio stays behind `view_sales_portfolio`. Admin Manage cards can remain for administrators but should not be the sales user’s path.

## Risks

- Bulk promotion of 216 rows creates duplicates.
- Hard delete that ignores sales foreign keys destroys or fails unpredictably.
- Archive that does not change the default list looks like a bug.
- A second financial total in Sales will drift from Finance.

## Priority

Priority 1: archive/list mismatch, delete-check gaps, and no silent import of exceptions. Priority 2: profile backfill and research view. The 14-account claim is not a priority because it is not evidenced here.
