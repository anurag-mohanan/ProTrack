# Sales customer directory

Status: **PARTIAL**

The customer-first directory was already committed at `42d2d6af8ac23536b0e9f9dff2787c047a849436`. The earlier write-up is `docs/PROSOHM_SALES_CUSTOMER_DIRECTORY_REDESIGN_REPORT.md`. This pass did not rebuild it.

## Current experience

Sales navigation is Customers at `/sales/customers`. Pipeline, contacts, portfolio, and work queue are not in the Sales menu. Their routes return to Customers. Customer, contact, opportunity, and activity data remain.

The directory lists existing master customers, active before inactive. It shows company, primary contact, designation, email, phone, website, LinkedIn, location, owner, customer since, and last activity. Search and filters are server-side. The detail drawer covers the company, contacts, notes, activity, and related projects.

## This pass

The shared pearl tokens apply to the directory through the existing theme. An isolated browser session showed Prosohm Mills, Ada Lovelace, Buyer, the email, and the website link inside the main sidebar.

## Still open

- Columns cannot be dragged into a new order.
- Owner assignment is a user id.
- The customer-since range filter is on the API and not on the page.
- Contact editing is add, make primary, and remove from the company.
- Import stays on the admin customer page.

`tests/test_sales_customer_directory.py` was included in the 19 passing tests on a temporary database.
