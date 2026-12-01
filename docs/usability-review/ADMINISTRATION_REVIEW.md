# Administration and system management review

Phase A audit only. No permissions or settings were changed.

## Existing functionality audited

System Administration is a separate shell (`AdminLayout`) with:

| Sidebar | Path |
| --- | --- |
| Overview | `/admin/dashboard` |
| Create | `/admin/create` |
| Manage | `/admin/manage` |
| Import / Export | `/admin/imports` |
| System Settings | `/admin/settings` |
| Audit & Maintenance | `/admin/audit` |

`canAccessAdministration` is true only when the user has the system-administration module **and** an admin role. The Sales block was added to this sidebar as links that leave the admin shell (`/customers`, `/sales/contacts`, `/sales/portfolio`, `/sales/work-queue`).

The main Engineering dashboard, for the admin role group, also loads system health (active users, database health, services, backups, email, audit counts). Those queries are enabled only when `roleGroup === 'admin'`.

Create actions on the engineering dashboard still route to `/admin/customers` and `/admin/users`.

Manage hub cards still include customers, sales portfolio, sales contacts, sales work queue, and engineering contacts, mixed with users, teams, and other masters.

## Usability problems

- An administrator sees two dashboards: the engineering dashboard with system-health cards, and `/admin/dashboard`. Operational project widgets and platform health are on the same engineering page for that role.
- Sales links inside System Administration duplicate the main Sales section. They are useful as a jump, and noisy as a second module.
- Import/export, backup, diagnostics, and audit are correctly behind the admin shell. They should not appear in Engineering Operations. They do not, except through the system-health strip on the admin’s engineering dashboard and the “System Administration” sidebar entry.
- Future Modules are not admin-only. They are disabled rows in the main sidebar for everyone.
- Customer delete and archive are admin-only (`canDeleteRecords` is admin role). The dependency check and the list behaviour are documented in the customer-master audit. Archive does not remove the row from the accounts grid.

## Duplicate administration

- User management, customer management, and contacts exist as admin Manage cards and, for customers, as the Sales Accounts page.
- Engineering contacts (`/admin/contacts`) and sales contacts (`/sales/contacts`) are different tables. The Manage hub label “Contacts” is easy to confuse with Sales contacts. Do not merge the tables.

## Permissions

No change is recommended that grants a non-admin the admin shell. Sales visibility must stay on sales specials. Report visibility must stay on report permissions. IT administration visibility is too wide and is recorded in the IT review, not fixed here.

## Proposed structure

- Engineering dashboard: operational cards only.
- System dashboard: health, backups, email, services, imports, audit.
- Remove the duplicate Sales block from the admin sidebar once the main Sales section is the supported entry. Keep the routes.
- Leave Future Modules out of the operational sidebar. A roadmap note can live under System Settings if management wants it visible to admins only.

## Risks

Removing admin Manage cards for customers before Sales accounts is accepted would hide customer create/edit from admins who do not look at Sales. Create and edit must remain on the account workspace.

## Priority

Priority 2 for splitting system health off the engineering dashboard. Priority 3 for duplicate sales links.

## Dependencies

Dashboard role group, admin portal gate, customer delete behaviour.
