# Stage 5 HR, Sales and Admin consolidation implementation report

Date: 1 December 2026. Developer environment only. Production was not opened.

Status: **PARTIAL**

## 1. Executive summary

The six HR process pages are now one **HR** sidebar entry, with an in-page switcher. Sales Accounts, Contacts, Portfolio, and Work queue are now one **Sales** entry in both the main sidebar and the Admin sidebar. Admin’s own workspace was already one entry and six sections; those sections were left as they are. Finance, IT, Projects, Workforce, and Analytics were not redesigned. No permission rule, calculation, or database row was changed.

## 2. Pre-implementation audit

`docs/STAGE_5_PRE_IMPLEMENTATION_AUDIT.md`.

HR’s six `human_resources` routes were separate sidebar links. Performance, Engineering Skills, Organization Chart, and Help Desk use other modules, so they stay separate. Sales repeated four links in two sidebars. Admin primary navigation was already System Administration, with Overview, Create, Manage, Import / Export, System Settings, and Audit & Maintenance inside the shell. There is no RFQ or quotation area. Leave and Attendance are still the non-functional Analytics rows and were not built.

## 3. Navigation changes

| Area | Before | After |
| --- | --- | --- |
| HR processes | HR Dashboard, Onboarding, Training, Exit process, Past employees, Process Audit | HR |
| Shared people tools | Performance, Engineering Skills, Organization Chart, Help Desk | Unchanged |
| Sales, main sidebar | Accounts, Contacts, Portfolio, Work queue | Sales |
| Sales, admin sidebar | The same four links | Sales |
| Admin workspace | Overview, Create, Manage, Import / Export, System Settings, Audit & Maintenance | Unchanged |
| Finance, IT, Projects, Workforce, Analytics | Existing entries | Unchanged |

## 4. HR workspace

Switcher: Dashboard (`/hr`), Onboarding, Training, Exit, Past employees, Process audit. The dashboard still shows live headcount, filters, and the existing drill-downs. The other pages are the existing screens. All six routes stay behind the `human_resources` module.

## 5. Sales workspace

Default view is Accounts at `/customers`. The switcher adds Contacts, Portfolio, and Work queue only when the existing sales specials already allow them. `/admin/customers` uses the same customer page and does not show the Sales switcher. No customer row was edited. The header states that quotations stay in Zoho. No RFQ or quotation page was added.

## 6. Admin workspace

The admin shell still opens Overview, Create, Manage, Import / Export, System Settings, and Audit & Maintenance, plus one Sales link and the return to Engineering Operations. User, role, settings, and audit pages were not rebuilt.

## 7. IT and Finance boundaries

Finance remains under Operations. IT remains its own section, including IT Administration. Neither was edited.

## 8. Route compatibility

Checked in the admin browser:

- `/hr` loaded the dashboard, 12 employees, and the existing period filters.
- The switcher opened `/hr/onboarding`. The HR sidebar item stayed active.
- `/customers` showed Accounts, Contacts, Portfolio, and Work queue.
- The switcher opened `/sales/work-queue`.
- `/admin/dashboard` showed the six admin sections and one Sales link.

Direct routes were not removed.

## 9. Permission validation

The switchers call the existing helpers. A user without the HR module still does not get the HR entry. A user without sales-profile view still gets no Sales entry. Contacts and Portfolio stay behind their existing specials.

No restricted user was signed in. The known test password was not retried. No role or permission was edited.

`tests/test_performance_reviews_permissions.py` was included in the regression run and passed with the other files.

## 10. UI validation

| Viewport | Result |
| --- | --- |
| 1280×800 | HR switcher ended at x=1241. Page scroll width 1265. Sales switcher wrapped under the title and ended at x=1256. Page scroll width 1280. |
| 1440×900 | Sales work queue switcher ended at x=1416. Page scroll width 1440. |

No horizontal overflow. Projects, Workforce, Analytics, Finance, and IT were still separate sidebar entries.

## 11. Regression testing

- `npx tsc -b` in `frontend`: exit 0.
- `tests/test_hr_process_control.py`, `tests/test_performance_reviews_permissions.py`, `tests/test_sales_profile.py`, `tests/test_sales_work_queue.py`: **13 passed** (41.13s).
- Playwright was not run. No assertion was edited.

## 12. Code and data changes

- `frontend/src/utils/permissions.ts`
- `frontend/src/components/layout/AppSidebar.tsx`
- `frontend/src/components/layout/AppBreadcrumbs.tsx`
- `frontend/src/components/layout/AdminSidebar.tsx`
- `frontend/src/components/hr/HrWorkspaceHeader.tsx`
- `frontend/src/components/sales/SalesWorkspaceHeader.tsx`
- `frontend/src/components/workforce/WorkforceViewSwitch.tsx` (optional label only; Workforce behaviour unchanged)
- HR pages: dashboard, onboarding, training, exit, past employees, process audit
- Sales pages: customers, contacts, portfolio, work queue
- `docs/STAGE_5_PRE_IMPLEMENTATION_AUDIT.md`
- `docs/STAGE_5_HR_SALES_ADMIN_CONSOLIDATION_IMPLEMENTATION_REPORT.md`

No migration. No employee, customer, or permission data was written.

## 13. Environment

Local Vite `http://localhost:5173` and API `http://127.0.0.1:8000`, developer admin. Production was not used.

## 14. Limitations

- Restricted HR and Sales roles were not signed in.
- Admin Create, Manage, Settings, and Audit pages were confirmed in the sidebar, not each opened.
- Sales Portfolio was not opened, so no allocation was previewed or applied.
- Performance, Skills, Organization Chart, and Help Desk remain separate because they are not HR-module pages.

## 15. Final status

**PARTIAL**

The admin session confirmed the HR and Sales workspaces, the preserved Admin shell, and both desktop widths. Restricted-role navigation was not signed in, so this is not a full pass. Stage 6 was not started.
