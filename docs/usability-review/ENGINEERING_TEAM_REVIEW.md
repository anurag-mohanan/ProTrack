# Engineering team leaders and designers review

Phase A audit only. No application changes were made. No designer session was observed in the browser for this review.

## Existing functionality audited

Daily surfaces a designer or team leader actually has code for:

- Planning Board, when the role is a planning-board role: only Planning Board and Help Desk in the main strip (`getMainNavItems`).
- Otherwise: Projects (“My Projects” when the dashboard role group is `staff`), Timesheets, Workload, Resource Planning, Calendar, Planning Board, Assistant.
- Timesheet entry routes under `/timesheets`.
- Project workspace for the jobs they open.
- Help Desk, which is filed under the Human Resources sidebar section even though every role is expected to raise tickets.

## What users need immediately

From the board payload and the timesheet module, the daily set is:

- Which tool number they are on.
- Who else is on it (designer and surfacer are both resolved in `_batch_worker_names`).
- Hours used against the quote.
- Whether the job is on hold or late.
- A one-step path into timesheets.

The board row already attempts this. Part description is absent. The tool number can wrap-clip. Due date and stage compete with designer name.

## Unnecessary information

- A separate Projects visual plus the board, for people who only need “my jobs”.
- Assistant as a peer of Timesheets.
- Predictive Intelligence in Operations, which designers with report permission can see even though it is not a daily design task.
- Future Modules (Customer Portal, Procurement, Knowledge Base, Document Management) are disabled buttons in every expanded sidebar, including staff who cannot open them.

## Screens that are difficult or click-heavy

- Logging time is a different section from seeing the job. The board does not deep-link a timesheet for that project. That behaviour was confirmed by reading `PlanningBoardPage.tsx`; no extra timesheet action is rendered on `ProjectRow`.
- Workload, resource planning, and calendar are three destinations for “am I free / who is free”.
- Global search does not search the board or timesheets. `AppGlobalSearchBar` always navigates to `/projects?search=`. A designer whose home is the board is sent to a different project UI.

## Navigation judgement

The planning-board role nav is the closest match to daily use. The full Engineering Operations strip is not. Help Desk under Human Resources is not where a designer will look.

## Information that is split apart

Assignment (project), capacity (workload and resource planning), and leave/calendar are three modules. The board already knows designer and surfacer. It does not know remaining capacity. That split is real; merging the screens should not merge the calculations.

## Data integrity

Same hours and progress rules as the engineering-management review. Designers see stored actual hours and a milestone percent. Neither is labelled with its definition on the card.

## Permission issues

`isPlanningBoardRole` hides Projects, Timesheets, Workload, Resource Planning, and Calendar. If those people must enter timesheets, the reduced nav does not show Timesheets. This audit did not list which named roles set that flag beyond the function. Confirm the role list before treating the reduced nav as correct.

## Proposed improvements

- One Projects entry that opens the board, with “My jobs” as the default filter for staff.
- Timesheets remain one click from the sidebar for anyone who must submit time.
- Move Help Desk out of the HR group.
- Hide Future Modules from this audience.
- Do not add new planning data to the card.

## Risks

Collapsing the board role’s short nav into the full Projects workspace can expose management actions (create, archive, financial fields) unless those stay permission-gated. They are gated today on the project workspace; a shared board must keep that.

## Priority

Priority 2. The missing Timesheets item on the planning-board role nav is Priority 1 if those roles are required to submit time. Not confirmed against a live user record in this audit.

## Dependencies

Role matrix in `permissions.ts`, timesheet module flag, and the Projects consolidation proposal.
