# HR review

Phase A audit only. No application changes were made.

## Existing functionality audited

Human Resources sidebar (`HR_SECTION_NAV`):

| Label | Path | Module gate |
| --- | --- | --- |
| HR Dashboard | `/hr` | Human Resources |
| Onboarding | `/hr/onboarding` | Human Resources |
| Training | `/hr/training` | Human Resources |
| Exit process | `/hr/exit-process` | Human Resources |
| Past employees | `/hr/past-employees` | Human Resources |
| Process Audit | `/hr/process-audit` | Human Resources |
| Performance | `/performance` | Performance |
| Engineering Skills | `/skills` | Dashboard module |
| Organization Chart | `/organization` | Dashboard module, plus org-chart permission |
| Help Desk | `/help-desk` | Tickets |

There is no separate attendance product and no leave-balance product in this navigation. The analytics catalog includes “Leave (future)” and describes it as planned after a GreytHR sync. Holiday maintenance is under administration settings (`delete_holiday` in settings API), not under the HR sidebar.

Employee records used by HR processes are users (`/admin/users` and related), not a second people master inside `/hr`.

## Usability problems

- Ten sidebar rows for HR, four of which are lifecycle steps of the same employment record (join, train, exit, past).
- Help Desk is company-wide and is grouped under Human Resources. Designers and engineers will not treat ticket filing as an HR task.
- Engineering Skills and Organization Chart sit in the HR block but are not gated by the HR module. They appear for dashboard users who pass the org-chart check.
- Performance is a separate module and a separate sidebar item, with review routes at `/performance/reviews`. That is justified as its own workflow. It does not need four sibling lifecycle links beside it.
- Process Audit is an HR control page exposed at the same level as daily employee work.

## Redundant pages

No duplicate employee master was found inside HR. The duplication is structural: user administration (admin) and HR lifecycle pages both describe people, and skills exist both as an engineering page and as an input to performance.

Onboarding, training, exit, and past employees should stay separate functions. They can be tabs of one People lifecycle workspace. They should not be deleted.

## What should stay separate

- Performance reviews and the review workspace. Different permission module, different legal sensitivity.
- Help Desk. Different audience.
- Holiday and policy settings. Administrative, not a daily HR dashboard card.

## Workforce

HR does not own workload, resource planning, or the engineering calendar. Those are Operations / Engineering. Do not fold them into HR. A “Workforce” HR group would only be naming, and it would collide with the proposed Workforce & Planning workspace.

## Permission issues

Skills and the org chart use the dashboard module, so they are not actually “HR-only” pages. Moving them visually into an HR group without changing permissions is safe. Moving them behind the HR module would hide them from engineering managers. Do not do that without approval.

## Proposed structure

1. People — HR dashboard plus onboarding, training, exit, and past employees as views.
2. Performance — keep `/performance` and reviews.
3. Skills and org chart — keep available to engineering, not buried only in HR admin.
4. Help Desk — own item, not under HR.
5. HR administration — process audit, and links to holiday settings for HR admins only.

Leave and attendance should not be added as empty navigation. The product does not have those screens.

## Risks

Merging lifecycle routes into tabs must preserve deep links (`/hr/onboarding` and the others). Those URLs are already registered.

## Priority

Priority 3. No HR data-integrity defect was identified in this pass.

## Dependencies

Ticket module placement, performance module, org-chart special permission.
