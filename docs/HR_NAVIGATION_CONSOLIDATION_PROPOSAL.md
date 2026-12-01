# HR navigation consolidation proposal

Phase A recommendation. Not implemented.

## Existing navigation

See `HR_SECTION_NAV` in `frontend/src/utils/permissions.ts`.

- `/hr` dashboard
- `/hr/onboarding`
- `/hr/training`
- `/hr/exit-process`
- `/hr/past-employees`
- `/hr/process-audit`
- `/performance` and `/performance/reviews/:reviewId`
- `/skills`
- `/organization` (only if `canViewOrganizationChart`)
- `/help-desk` and `/help-desk/tickets/:ticketId`

Holiday records are edited through settings APIs, not this sidebar. Leave balances are not implemented. The analytics hub marks Leave as future.

There is no HR employee master separate from users.

## Existing functionality to retain

Onboarding checklists, training, exit, past employees, process audit, performance cycles and sheets, skills, org chart, and help-desk tickets. None of these should be deleted. Routes should keep working.

## Proposed consolidation

**People** (`/hr`): dashboard plus tabs or views for Onboarding, Training, Exit, Past employees.

**Performance** (`/performance`): unchanged module and permission.

**Capability:** Engineering Skills and Organization Chart remain available to roles that can open them today. They may be grouped visually near People. They must not require the HR module.

**Help Desk:** move to the work sidebar. Ticket permissions stay `MODULE_TICKETS`.

**HR administration:** Process Audit, and a link to holiday settings, visible to HR administrators only. Do not add Attendance or Leave pages.

Workforce planning (workload, resource planning, engineering calendar) stays out of HR.

## Permissions

No new HR specials. Do not hide skills or the org chart behind Human Resources module access. Do not show process audit to every engineer.

## Risks

Bookmarks to `/hr/onboarding` and the other lifecycle paths. Help Desk users who learned to look under HR for one release. Both are handled by keeping URLs and only changing the sidebar group.

## Priority

Priority 3.
