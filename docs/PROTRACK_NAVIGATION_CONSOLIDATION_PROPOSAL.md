# Navigation consolidation proposal

Phase A recommendation. Not implemented.

## Current navigation

Built in `frontend/src/utils/permissions.ts` and rendered by `AppSidebar.tsx`. Admin uses `AdminSidebar.tsx`.

**Engineering Operations:** Dashboard, Projects, Timesheets, Workload, Resource Planning, Calendar, Planning Board, Assistant.

**Operations:** Finance, Reports & Analytics (`/analytics`), Engineering Reports (`/reports`, only if the analytics module is absent), Predictive Intelligence (`/predictive`, if the user can view reports), Management Cockpit (`/management`, same gate).

**Human Resources:** HR Dashboard, Onboarding, Training, Exit process, Past employees, Process Audit, Performance, Engineering Skills, Organization Chart, Help Desk.

**IT Operations:** IT Dashboard, Assets & Inventory, Requests, Software & Licenses, Reports, Administration.

**Sales** (if `view_sales_profile`): Accounts, Contacts, Portfolio (if `view_sales_portfolio`), Work queue.

**Future Modules** (disabled, no routes): Customer Portal, Procurement, Knowledge Base, Document Management.

**System Administration** (admin role and module): one entry in the main sidebar, then Overview, Create, Manage, Import / Export, System Settings, Audit & Maintenance, plus a duplicate Sales list.

Planning-board roles see only Planning Board and Help Desk in the main strip.

## Problems

- Two project homes.
- Three workforce homes.
- Reports in Operations, Engineering Reports, IT, Finance, and Admin.
- Predictive Intelligence is a full Operations item. The page is implemented (portfolio, project, resources, accuracy, scenarios). “Unused” is a product judgement, not dead code. Removing the sidebar entry does not require deleting services.
- Future Modules are visible and disabled for every user.
- Help Desk is filed under HR.
- Knowledge Base exists as a route (`/knowledge`) and again as a disabled future item.
- Sales research exceptions are not in the Sales nav.
- Global search always opens `/projects?search=`, ignoring Sales, Finance, HR, and IT.

## Proposed navigation

**Work**

- Dashboard (operational only).
- Projects (opens the Planning Board; list and archive are views).
- Timesheets.
- Workforce & Planning (Workload, Resource Planning, Calendar as views).
- Help Desk.

**Commercial**

- Finance.
- Sales (Accounts as the home; Contacts, Work queue, and held research as views; Portfolio only with the existing portfolio permission).

**Insight**

- Reports & Analytics (the only report door).
- Management Cockpit (executives who already have report access).

**People**

- People (HR dashboard and lifecycle views).
- Performance.
- Skills and Organization Chart stay available to engineering roles that have them today.

**IT**

- Unchanged six-item pattern, with Reports and Administration tightened as in the IT review.

**System**

- System Administration for admin roles only. No Sales duplicate. System health lives here, not on the engineering dashboard.

**Hidden from the operational sidebar**

- Predictive Intelligence (route remains).
- Future Modules.
- Engineering Reports as a second top-level item, after its contents are linked from the hub.
- Standalone Planning Board, Workload, Resource Planning, and Calendar items.

## Role effects

| Role pattern | Must still see | Must not gain |
| --- | --- | --- |
| Designer / planning-board role | Board, timesheets if they submit time, help desk | Finance, sales, admin, portfolio |
| Engineering manager | Projects workspace, workforce views, timesheets | Admin shell |
| Director of Sales | Accounts, contacts, work queue, portfolio | Unrelated admin masters |
| Managing Director | Accounts, contacts, work queue, reports they already have | Portfolio, unless the special is granted |
| IT viewer | IT operations views | IT administration, if the permission check is narrowed |
| System admin | System shell and everything they have today | No new bypass |

No permission key should be added or removed in the first navigation change. Visibility should reuse current module and special checks.

## Department notes

Engineering wants one project surface. Designers need timesheets to stay obvious. Finance wants a single calculator and a single report door. HR wants fewer lifecycle links, not a new leave product. IT is already grouped. Sales wants the 216 held research rows reachable without lookup-configuration rights. Administration wants system health off the engineering dashboard.

## Risks

- Deep links and bookmarks to `/planning-board`, `/workload`, `/predictive`, and `/reports` must keep working.
- Hiding Predictive Intelligence removes a screen some managers may still open. Confirm with them before hiding it.
- Putting research exceptions in Sales increases the chance someone promotes a duplicate customer. Promotion stays a deliberate action.

## Dependencies

Projects proposal, reports proposal, HR proposal, sales and customer proposal. Implement navigation only after those information architectures are accepted. The sidebar change itself is mostly labels and which path is the default.
