# Sales Phase B implementation report

Date: 26 November 2026.

Status: **PARTIAL**. The sales profile, API, permissions, audit and customer-list behaviour are implemented and covered by `tests/test_sales_profile.py` (4 passed). The customer screen was not clicked through in a browser. The application was not started against `protrack.db`.

## 1. Architecture verified

`docs/SALES_MODULE_AUDIT.md` still matches the code. `customers.id` is the commercial account id. Projects use `customer_id`. Finance quotes use `customer_id`. There was no sales profile, parent company, or research table. Zoho in this repo is mail only. Phase C stays blocked: no research file was opened or imported.

## 2. Existing components reused

- `Customer` remains the company master. The profile is a child row, not a second master.
- Users are the sales owners. Virtual users, inactive users, archived users and deleted users are rejected.
- Special permissions in `app/core/access_control.py`, the same mechanism as the rest of ProTrack.
- `log_activity` writes to `activities` with the existing `customer_updated` and `settings_updated` actions. No new audit table and no new activity enum value.
- Customer list, customer detail drawer and the settings-style lookup rows.
- Startup schema sync (`phase114`), the same pattern as the other phases. Alembic was not given a new revision; this repo applies additive sync on startup.

## 3. Sales profile data model

`customer_sales_profiles.customer_id` is the primary key and a foreign key to `customers.id`. One profile per customer. No separate sales account id.

Fields: account type, relationship status, priority, owner user, sales notes, created by, updated by. Customer name, code and general notes stay on `customers`.

Classifications are rows in `sales_account_types`, `sales_relationship_statuses` and `sales_priorities`. Suggested values are seeded once. They are not written onto existing customers.

A customer with no profile stays without one until someone creates it.

## 4. Database migration

`app/db/phase114_sales_profile_schema_sync.py`, registered in `app/main.py`.

It creates the four tables if they are missing and seeds missing lookup codes. It does not add columns to `customers`, `projects` or `quotes`, and it does not insert profiles.

The seed is idempotent. Running it twice does not duplicate lookup codes or customer rows.

Rollback, if required before any profile data must be kept: drop `customer_sales_profiles`, then `sales_account_types`, `sales_relationship_statuses` and `sales_priorities`. There is no automatic downgrade. Customer, project and finance rows do not need to be restored because they are not modified.

## 5. Customer UI

The existing customer page shows a Sales section: customer id and name from the customer record, account type, relationship status, owner, priority, sales notes, and profile status (`Not created` or `Created`).

Admins keep `/admin/customers`, including customer create and edit.

Users who may view a sales profile but are not administrators get the same page at `/customers`, listed in the main navigation. They can read customers and edit only the sales fields their specials allow. They cannot create, edit or delete the customer master. Customer writes remain Admin-only.

List columns and filters: account type, relationship status, sales owner, priority. Customers without a profile remain in the unfiltered list. A sales filter returns only matching profiles. Name and code search is unchanged.

## 6. API

- `GET /api/v1/sales/lookups`
- `POST /api/v1/sales/lookups/{kind}` and `PATCH /api/v1/sales/lookups/{kind}/{id}`
- `GET /api/v1/sales/owner-candidates`
- `POST /api/v1/sales/profile-summaries`
- `GET|POST|PATCH /api/v1/sales/profiles/{customer_id}`

`GET` of a customer with no profile returns the customer identity and `profile: null`. A second create returns 409. An unknown customer returns 404.

Customer list accepts `sales_account_type_id`, `sales_relationship_status_id`, `sales_owner_user_id` and `sales_priority_id`.

## 7. Permissions

Backend enforced. Admin holds every special, including `configure_sales_lookups`.

Director of Sales: view, create, edit notes, assign owner, change account type, change relationship status, change priority. Not classification configuration.

Managing Director: view only.

Other roles: none, unless an administrator grants a special.

Changing a field requires that field's special. Editing notes does not grant owner assignment. Assigning an owner does not grant notes or classification changes. Creating a profile requires `create_sales_profile`, plus the field special for every field sent.

Customer master create, update and delete stay Admin-only. Reading the customer list is allowed for Admin and for `view_sales_profile`, so the sales screen can open. A designer without that special still receives 403 on both the customer list and the sales profile.

## 8. Audit

Profile create and update write `activities` for the customer id: user, timestamp, `customer_updated`, module `sales`, previous snapshot and new snapshot. The new value includes a `changes` list with previous and new display values for account type, relationship status, owner, priority and notes.

Lookup changes write `settings_updated`.

Profiles are not deleted by this phase.

## 9. Tests

`tests/test_sales_profile.py`

- Schema sync leaves customer columns, customer id, name, notes, project link, quote count and profile count unchanged, and does not create a research table.
- Create, duplicate create, missing customer, notes and priority update, audit previous/new values.
- Designer denied. View-only user can read customers, cannot create a customer, cannot create a profile. Assign-only user can set an owner and cannot edit notes. A virtual user cannot be an owner.
- Unfiltered customer list includes a customer with no profile. An account-type filter returns only the matching customer. Code search still works.
- Admin can add an account type. A view-only user cannot.

## 10. Test results

`python -m pytest tests/test_sales_profile.py -q` → **4 passed**.

The full application suite was not re-run. The customer screen was not opened in a browser.

## 11. Data integrity

The profile primary key is `customers.id`. Invalid customers are rejected. A second profile for the same customer is rejected. The migration does not rewrite customer, project or quote ids. Sales notes are a different column from `customers.notes`. Tests assert the general notes and the project foreign key after a profile is saved.

## 12. Status

**PARTIAL**

The profile works through the API and is wired into the customer screen. Browser confirmation of that screen is outstanding.

## 13. Known limitations

- No research import, matching, merge, contacts, activities, opportunities, revenue, Zoho, RFQ or quotation work.
- Sales users who are not Admin can read the customer master because the customer list is the screen this profile lives on. They cannot change it.
- The customer page at `/admin/customers` is still inside administration. Directors use `/customers`.
- Profile rows are not deleted from the screen.
- Account revenue is not shown.

## 14. Issues to resolve

Open the customer screen as Admin and as a Director of Sales and confirm the empty state, save, filters and the read-only fields before calling the UI complete.

## 15. Research

No research records were imported. No research file was read for this phase.

## 16. Account ids

No new commercial account id was introduced. Existing `customers.id` values are unchanged.

## 17. Customers, projects and finance

The migration does not alter those tables. The tests check the seeded customer, its project link and the quote row count.

## 18. Next phase

Phase C remains blocked until a designated research file is supplied and approved. Do not start it from an older or sample spreadsheet.
