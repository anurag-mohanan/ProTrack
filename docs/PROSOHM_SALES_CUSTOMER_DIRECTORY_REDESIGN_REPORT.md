# Prosohm Sales customer directory redesign

Status: **PARTIAL**

Branch: `rca/shared-regression-recovery`  
HEAD: `5fe739c0d4c0892b88a7741dd6fad0caba794965`  
No commit, push, merge, or deploy.

## Existing Sales UI

Sales previously exposed Accounts, Pipeline, Contacts, Portfolio, and Work queue. Those screens sit on the canonical customer master plus sales profiles, sales contacts, activities, notes, and the uncommitted opportunity pipeline. The customer table already had name, code, address, city, state, country, website, active flag, and primary contacts (`contacts.is_primary`). Company LinkedIn, industry, customer-since, and contact LinkedIn were not on the master records.

Every row in `customers` is an existing Prosohm customer. Prospects and held import rows are not customer master records, so they are not classified as existing customers and they are not listed in this directory.

## What the directory does

Sales now has one navigation item, **Customers**, at `/sales/customers`. That page is the Sales landing page.

The directory is a compact table: company, primary contact, designation, email, phone, website, LinkedIn, location, owner, customer since, and last activity. Company stays first and sticky. Columns can be shown, hidden, and reset. The choice is stored in the browser. Drag reorder is not implemented.

Search, status, country, state, activity period, and missing website / LinkedIn / primary contact filters run on the server. Customer-since range and owner filters exist on the API. The page does not yet expose the since-range control, and owner change asks for a user id rather than a person search.

Active customers sort before inactive customers, then by the selected column, then by name. A column sort does not drop the active/inactive grouping.

The detail drawer shows the company, website, LinkedIn, address, industry, classification, owner, customer since, notes, primary contact, other contacts, related projects, recent activities, and account notes. Authorized users can add a contact, set the primary contact, deactivate a contact relationship without deleting the person, add a note, and edit the company. Website and LinkedIn values accept a bare domain and reject non-http schemes.

## Removed from the Sales experience

These entry points now redirect to `/sales/customers`:

- `/sales/pipeline`
- `/sales/contacts`
- `/sales/portfolio`
- `/sales/work-queue`
- `/admin/sales-contacts`
- `/admin/sales-portfolio`
- `/admin/sales-work-queue`

The admin hub no longer lists portfolios, sales contacts, or the work queue. The old accounts page no longer links to those screens.

## Retained

Customer, contact, project, quote, invoice, activity, and note tables are unchanged as records. Opportunity, sales-contact, portfolio, and work-queue services and APIs remain because other modules and existing tests use them. Their pages remain in the repository. They are not in the Sales navigation.

The admin customer master at `/customers` remains for engineering and administration. Import and held-account review stay on that page.

## Schema

`phase122` adds nullable columns when they are missing:

- `customers.linkedin_url`
- `customers.industry`
- `customers.customer_since`
- `contacts.linkedin_url`

This runs on startup for the database in use. It was not applied to the primary `protrack.db` or to PostgreSQL production. No Alembic revision was added.

## Permissions

View uses `view_sales_profile`. Create and edit use `manage_customers`. Assigning another owner uses `assign_sales_owner`. Notes use `add_sales_note`. A view-only user can list customers and receives 403 on create. No new permission was granted.

## Tests

`tests/test_sales_customer_directory.py` on a temporary SQLite file, with live FX disabled:

- 4 passed
- URL validation, including rejection of a `javascript:` link
- active customers before inactive customers
- search by website and contact name
- missing LinkedIn filter
- duplicate name rejection
- primary contact change and contact deactivation
- notes and owner-change history
- related project `T-100` on the seeded customer
- pagination without repeated rows
- view-only create denied

Frontend `tsc -b` completed with exit 0.

## Browser validation

Isolated API on `127.0.0.1:8092` and Vite on `127.0.0.1:5175`, using a disposable SQLite file. Confirmed that file was not `protrack.db`. Both processes were stopped after the review.

Checked:

- Sales navigation contains only Customers.
- The directory lists Prosohm Mills with Ada Lovelace, Buyer, email, phone, and website.
- Search for `Ada` returns that customer and hides the inactive Dormant Works row.
- The drawer shows the company, website, location, primary contact, and customer since.
- `/sales/pipeline` returns to `/sales/customers`.
- At a 390px width the title, filters, count, and company column remain usable. Further columns scroll horizontally.

Screenshots:

- `sales-customers-desktop.png`
- `sales-customers-drawer.png`
- `sales-customers-phone.png`

## Remaining limitations

- Columns can be shown, hidden, and reset. They cannot be dragged into a new order.
- Owner assignment is a user id, not a searchable employee list.
- The customer-since range filter is available on the API and not yet on the page.
- Contact changes cover add, make primary, and remove from the company. A full contact editor is not in the drawer.
- Customer import stays on the existing admin customer page.

## Recommended next steps

Add drag column order, a searchable owner field, and the customer-since range on the page. Leave the underlying pipeline and portfolio APIs in place until a separate review decides whether those products are still required outside Sales.
