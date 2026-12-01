# Stage 5 pre-implementation audit

Date: 1 December 2026. Branch `rca/shared-regression-recovery`. Working tree already contains uncommitted Stages 1–4. This audit did not change application code. Production was not opened.

## 1. Current navigation map

Engineering Operations: Dashboard, Projects, Timesheets, Workforce, Assistant.

Operations: Finance, Analytics, Predictive Intelligence, Management Cockpit.

Human Resources: HR Dashboard, Onboarding, Training, Exit process, Past employees, Process Audit, Performance, Engineering Skills, Organization Chart, Help Desk.

IT Operations: IT Dashboard, Assets & Inventory, Requests, Software & Licenses, Reports, Administration.

Sales: Accounts, Contacts, Portfolio, Work queue. The same four links are repeated inside the Admin sidebar.

System Administration: one main-sidebar entry, `/admin/dashboard`. Inside the admin shell the workspace is already Overview, Create, Manage, Import / Export, System Settings, and Audit & Maintenance.

Future Modules remain disabled placeholders.

Projects, Workforce, and Analytics stay as previously consolidated.

## 2. HR

The six `human_resources` routes are one product split across the sidebar:

| View | Route |
| --- | --- |
| HR Dashboard | `/hr` |
| Onboarding | `/hr/onboarding` |
| Training | `/hr/training` |
| Exit process | `/hr/exit-process` |
| Past employees | `/hr/past-employees` |
| Process Audit | `/hr/process-audit` |

All six use `ModuleRoute` for `human_resources`. There is no separate employee-directory page; the dashboard drills into employee lists. Profiles, documents, leave, and attendance are not separate operational pages. Analytics still marks Leave and Attendance as not available.

These are different modules and must stay outside the HR-only entry:

- Performance (`/performance`, `/performance/reviews`) uses `performance`.
- Engineering Skills (`/skills`) uses `dashboard`.
- Organization Chart (`/organization`) uses `dashboard` plus the organization-chart check.
- Help Desk (`/help-desk`) uses `tickets`.

Folding those into an HR-only item would hide them from people who do not have the HR module, or would show HR operations to people who only have Help Desk or Skills.

## 3. Sales

Sales in the main sidebar is permission-filtered, not a fixed list:

- Accounts → `/customers`, requires sales-profile view or administration.
- Contacts → `/sales/contacts`, sales-contacts view.
- Portfolio → `/sales/portfolio`, sales-portfolio view.
- Work queue → `/sales/work-queue`, shown with Accounts.

`/customers` and `/admin/customers` both render `CustomersPage`. The operational customer master is that page. Sales activity, intelligence, and ownership live on the customer record and the three `/sales` pages. Exceptions and import prep are admin routes (`/admin/sales-exceptions`, `/admin/sales-import`), not sidebar sales items.

There is no RFQ or quotation workspace. Zoho is not represented in this navigation. Finance quotes stay in Finance.

## 4. Admin

Primary navigation is already one System Administration entry. The admin shell already groups users, roles, settings, master data, imports, and audit logs under six workspace links. Manage, Create, Settings, and Audit are directories of the existing pages. IT asset administration stays under IT Operations (`/it/settings`), not under this shell.

No further collapse of those six admin sections is needed. Rebuilding them would risk hiding a permission-filtered section.

## 5. IT and Finance boundaries

Finance remains the Operations entry `/finance`. IT remains its own section. Neither is part of HR, Sales, or Admin consolidation.

## 6. Permissions

Role defaults and specials stay as they are. HR routes stay behind `human_resources`. Sales routes stay behind the existing sales specials. Admin routes stay behind `canAccessAdministration` and `canAccessAdminPortalPath`. The switchers only list views the current checks already allow.

## 7. Fragmentation

- Six HR process links repeat one module.
- Four Sales links repeat in both the main sidebar and the admin sidebar.
- Performance, Skills, Organization Chart, and Help Desk look like HR clutter but are shared tools.
- Admin primary navigation is not fragmented.

## 8. Recommended consolidation

- One **HR** sidebar item for the six HR routes. In-page switcher. Other people-tools stay as their own items.
- One **Sales** sidebar item. Default Accounts (`/customers`). Switcher shows only the sales views the user can already open. Same function feeds the admin sidebar, so the duplicate sales list collapses there too.
- Leave the Admin workspace sections as they are.
- Do not add leave, attendance, RFQ, or quotation pages.
- Do not change Projects, Workforce, Analytics, Finance, or IT.

## 9. Proposed workspace structure

HR: Dashboard, Onboarding, Training, Exit, Past employees, Process audit.

Sales: Accounts, Contacts (if allowed), Portfolio (if allowed), Work queue.

Admin: unchanged Overview, Create, Manage, Import / Export, System Settings, Audit & Maintenance.

## 10. Routes to preserve

Every current HR, sales, customer, and admin URL stays. No redirects are required. `/admin/customers` remains the admin customer screen and does not get the Sales switcher.

## 11. Risks

- A Sales switcher on `CustomersPage` must not appear at `/admin/customers`.
- Highlighting must use the view paths, because `/sales/contacts` is not a child of `/customers`.
- Designers must still see Skills, Performance, and Help Desk.

## 12. Sequence

1. Collapse the six HR nav items and add the switcher on those pages.
2. Collapse Sales nav in both sidebars and add the switcher on the four sales pages.
3. Leave Admin, IT, Finance, Projects, Workforce, and Analytics behaviour in place.
4. Check the admin session at 1280×800 and 1440×900.
