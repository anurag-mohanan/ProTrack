# Usability optimisation implementation roadmap

Phase A plan. Nothing in this roadmap is approved or built.

Each phase should ship on its own. Do not start a later phase because an earlier one is “mostly” done.

## Phase 1 — Integrity corrections

**Includes**

- Finance: show excluded foreign documents beside INR totals; one exclusion rule for customer summary and FY turnover; correct the locked-rate comment. No new rate source.
- Customers: decide archive versus delete. If archive means `is_active = false`, the default accounts list must be able to hide inactive rows. Extend the delete check to sales profiles, sales children, and finance quotes before any hard delete is offered.
- Sales: do not import the 216 exceptions. Make the held-research list visible to sales viewers, not only lookup administrators.
- Reports: confirm each hub report uses the locked conversion and does not require an operational module. Record the matrix. Change only the rows that fail the check.

**Depends on:** a finance database with USD quotes (the developer `protrack.db` has zero quotes). Management decision on hard delete versus archive.

**Risk:** historical totals change when excluded quotes stop being silent zeros.

**Test:** one USD quote with a lock, one USD quote without a lock, one INR quote; archive a customer with no dependencies and confirm the list; delete-check a customer that has only a sales profile; designer still receives 403 on sales APIs.

**Approval:** Finance head for the total definition. Sales head before any research row is linked. No bulk delete.

## Phase 2 — Projects workspace

**Includes:** Planning Board as the default Projects view; list as a view; tool number fully visible; part description; designer and surfacer; quoted and actual labels; milestone percent labelled as milestones. Redirect `/planning-board`.

**Depends on:** Phase 1 only if customer or finance figures are added to the card. They should not be.

**Risk:** clipping remains if the 54px column stays. Planning-board roles must not gain create.

**Test:** long tool numbers; project with no milestones (0%); project whose stored actual hours differs from `calculate_hours` (document which number the card shows); staff “my jobs” filter.

**Approval:** Engineering management, because the list stops being the default.

## Phase 3 — Workforce and planning

**Includes:** one sidebar item, three existing views (workload, resource planning, calendar). Same calculations and the same URLs via redirect.

**Depends on:** Phase 2 only for sidebar space. No shared code with hours formulas.

**Risk:** none to capacity math if the pages are moved rather than rewritten.

**Approval:** engineering managers who use all three today.

## Phase 4 — Reports hub

**Includes:** remove extra sidebar report entries after each report has a hub link; drop Leave until it exists; drop duplicate AI placeholder titles.

**Depends on:** Phase 1 currency check for financial reports.

**Risk:** hidden export.

**Approval:** each department that loses a local report link.

## Phase 5 — Sidebar and department chrome

**Includes:** HR lifecycle as views; Help Desk moved; Predictive Intelligence removed from the sidebar only; Future Modules removed from the operational sidebar; system health cards only on the admin dashboard; Sales block removed from the admin sidebar.

**Depends on:** Phases 2–4 so the sidebar is not rearranged twice.

**Risk:** users who bookmarked Predictive Intelligence. Keep the route.

**Approval:** explicit approval to hide Predictive Intelligence and Future Modules. Do not delete the services.

## Phase 6 — Shared UI

**Includes:** table density, primary versus advanced filters, detail header pattern, dashboard card removal that does not change metrics.

**Depends on:** the workspace moves, otherwise screens are restyled and then moved.

**Risk:** low if components stay `PaginatedDataGrid` / `ServerPaginatedDataGrid`.

**Approval:** not required per screen if the pattern was accepted in this review. Still do not restyle finance totals before Phase 1.

## Not in any phase until a separate approval

- Merging customers.
- Importing or promoting the 216 exceptions.
- Building leave, attendance, RFQ, or quoting inside ProTrack.
- Deleting Predictive Intelligence services or data.
- Changing milestone progress math or timesheet actual-hour rules.
- Granting designers sales or admin access.

## Suggested order versus the brief

The brief’s order matches the evidence, with two adjustments. Customer “14 rows” is not a Phase 1 defect on the audited database. Research visibility and the archive/delete list behaviour are. Predictive Intelligence is a hide, not a deletion, and it waits until Phase 5 so report users are told where forecasts went.
