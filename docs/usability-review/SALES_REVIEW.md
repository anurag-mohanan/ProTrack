# Sales review

Phase A audit only. No imports, merges, contacts, or account edits were made.

RFQ and quotation management stay in Zoho. ProTrack Sales should not grow a quoting workflow. Awarded commercial results belong to Finance.

## Existing functionality audited

Sales sidebar (`getSalesNavItems`), shown only when `can_view_sales_profile` is held:

| Label | Path | Permission |
| --- | --- | --- |
| Accounts | `/customers` | view sales profile |
| Contacts | `/sales/contacts` | view sales contacts |
| Portfolio | `/sales/portfolio` | view sales portfolio |
| Work queue | `/sales/work-queue` | view sales profile |

The same pages also exist under `/admin/sales-contacts`, `/admin/sales-portfolio`, and `/admin/sales-work-queue`. Customers also remain at `/admin/customers`.

Accounts are `customers` rows. There is no second sales-account table. `customer_sales_profiles` stores qualification, research, owner, and potential for a customer. Contacts are `sales_contacts`, not engineering `contacts`.

Import hold-backs are `sales_import_exceptions`. Research preservation rows are `sales_account_sources`.

## Local database, 1 December 2026

Read-only counts on the developer `protrack.db`. This is not the server database.

| Record | Count |
| --- | --- |
| Customers | 971 |
| Active customers | 971 |
| Inactive customers | 0 |
| Sales profiles | 457 |
| Customers with no sales profile | 514 |
| Profiles pointing at a missing customer | 0 |
| Account source preservation rows | 216 |
| Import exceptions | 216, all resolution `OPEN`, application status `NOT IN APPLICATION` |
| Sales contacts | 0 |
| Sales activities | 0 |
| Quotes | 0 |

Import batches present: `92ec7635-20f0-4318-a0ff-e49930a2ea24` and `bdca96ed-37b0-4b09-b60a-b874912494dc`.

The statement that Sales Accounts shows only 14 companies is **not supported** by this database or by the list query. The accounts grid does not filter to 14 rows. Default page size is 25 (`DEFAULT_PAGE_SIZE`). The API list used by the grid does not add an `is_active` or “profile required” filter unless the user sets one. A user can still be looking at page one, a saved view, or a different host whose database was not counted here.

514 customers have no sales profile. The account page still lists customers; missing profile fields are filled in the grid as “Not Started”, “Unassigned”, and similar placeholders. Those 514 are not hidden by a profile join.

The 216 exceptions are the researched companies intentionally not imported. They are not a second customer master. They are absent from Accounts because they were held back, not because a filter dropped them after import.

## Usability problems

- Accounts, contacts, portfolio, and work queue are four sidebar items for one job. Portfolio is an allocation tool. Work queue is follow-up. Contacts are people on an account. They can be views of Accounts, with Portfolio remaining a privileged view.
- Held research (216 open exceptions) is not in the Sales sidebar. It is reached from the customer page link “Review held accounts”, and that link is rendered only when `canConfigureSalesLookups` is true. A director of sales who can view accounts but not configure lookups never sees the research pool in the sidebar.
- Contacts and activities are empty in this database. The screens exist. There is nothing to operate yet.
- Account business performance cannot be shown from Finance on this database: there are no quotes. The correct wiring is the customer financial summary, not a sales-side calculator. Sales must not reimplement awarded, invoiced, collected, or outstanding.

## Qualification, potential, ownership, follow-up

These fields already exist on the sales profile and the accounts grid (owner, research, qualification, potential, next follow-up, last activity). The work queue reads follow-up activities. No parallel task system is required. With zero activities, the queue is empty by data, not by a missing page.

## Integration principles (recommendation only)

- Keep `customers` as the only commercial account master.
- Keep the 216 exceptions and source rows unchanged until an authorised user links or promotes a specific company.
- Do not auto-merge. Do not create customers from ambiguous research rows in a batch.
- Linking means attaching research evidence to an existing customer id, or creating one customer when a person confirms it is not a duplicate.
- Profiles may be created for the 514 customers that lack one, but that is a backfill of empty classification, not an import. It still needs approval because it writes data.

## Permission issues

Managing Director defaults include view profile and view contacts, not portfolio. Director of Sales includes the editor and portfolio specials. Designers have neither. Admin bypasses specials. The admin portal still wraps `/admin/*`. Sales routes under `/sales` and `/customers` are the ones non-admin sales roles can open.

`canAccessAdminPortalPath` still requires an admin role for `/admin` paths. Sales users must not be sent back to `/admin/customers` for daily work.

## Risks

- Promoting exceptions without duplicate checks will create a second commercial name for an existing customer.
- Building sales financial totals will diverge from Finance.
- Hiding customers that have no profile would hide 514 accounts. Do not do that.

## Priority

Priority 1 for the research-pool visibility gap and for any future financial display that bypasses Finance. Priority 2 for folding contacts and the work queue into the account workspace. The “14 accounts” report is not a verified defect on this database.

## Dependencies

Customer master cleanup, finance summary, exception review permissions, and the rule that Zoho keeps RFQ and quoting.
