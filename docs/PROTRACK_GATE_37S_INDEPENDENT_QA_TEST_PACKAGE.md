# Gate 37S independent QA package for QA-001

Assignment status: **UNASSIGNED**.

QA-001 stays **open**. This document is the test package. It is not a sign-off.

## Who may sign

| Field | Value |
| --- | --- |
| Required role | Quality Assurance reviewer |
| Constraint | The reviewer must not be the engineer who changed `app/services/ai/modules/executive_wall.py` so the board uses approved timesheet hours. |
| Named tester | None. Do not treat the Gate 36 or Gate 37 author as this reviewer. |
| Sign-off | The reviewer completes every scenario, attaches the evidence, and writes Pass or Fail. Until that exists, the defect stays open. |

## Rule under test

Official actual hours are the sum of non-deleted timesheet entries whose timesheet status is **approved**.

Submitted, draft, and rejected entries add nothing. A deleted entry adds nothing. Billable and non-billable approved entries both count.

Quoted hours come from `Project.quoted_hours`. Timesheet approval must not change that column.

`Project.actual_hours` is a stored cache. The Planning Board card and the project workspace must not display it when it disagrees with the approved sum.

The board label is `Q {quoted}h / A {actual}h`. A null API number renders as an em dash. Integer hours have no decimal. Other hours use one decimal.

`_hours_metrics` turns a null quoted value into `0` before the card sees it. Scenario 8 expects that current behavior and asks the reviewer to record the card text.

## Environment

Use a new SQLite file created for this test. Do not open `protrack.db`, the production server, or a restored customer backup.

Seed one customer, one team, and one designer. Give every project a stored `actual_hours` value that is different from the expected actual, so a wrong source is visible. Leave that stored column unchanged after the test.

Open the Planning Board at `/projects` and the project workspace for the same tool. Record both.

## Evidence for every scenario

Capture all of the following:

- Tool number.
- Timesheet status and each entry's hours, including `is_deleted` if used.
- `Project.quoted_hours` and `Project.actual_hours` before and after the check.
- Planning Board card text.
- Project workspace actual hours.
- The wall or project API values for `quoted_hours` and `actual_hours`.

Pass only when the card actual, the workspace actual, and the API actual all equal the expected actual, the quoted value is unchanged, and the stored `actual_hours` column is unchanged.

## Scenarios

### 1. No timesheets

| Item | Value |
| --- | --- |
| Tool | `G37S-NONE` |
| Quoted hours | 320 |
| Stored actual hours | 240 |
| Timesheets | None |
| Expected quoted | 320 |
| Expected actual | 0 |
| Calculation | Approved entries do not exist. The stored 240 is ignored. |
| Procedure | Create the project. Open the board and the workspace. |
| Pass | Card reads `Q 320h / A 0h`. Workspace actual is 0. Quoted column is still 320. Stored column is still 240. |

### 2. Pending timesheets only

| Item | Value |
| --- | --- |
| Tool | `G37S-PEND` |
| Quoted hours | 100 |
| Stored actual hours | 50 |
| Timesheets | One submitted timesheet, one entry of 4.0 hours |
| Expected quoted | 100 |
| Expected actual | 0 |
| Calculation | Submitted hours are provisional and are excluded. |
| Procedure | Submit the timesheet. Do not approve it. |
| Pass | Card reads `Q 100h / A 0h`. The 4.0 hours do not appear as actual. |

### 3. Approved timesheets

| Item | Value |
| --- | --- |
| Tool | `G37S-APPR` |
| Quoted hours | 80 |
| Stored actual hours | 1 |
| Timesheets | One approved timesheet, one entry of 6.5 hours |
| Expected quoted | 80 |
| Expected actual | 6.5 |
| Calculation | The only approved entry is the official sum. |
| Procedure | Approve the timesheet, then open both screens. |
| Pass | Card reads `Q 80h / A 6.5h`. Workspace actual is 6.5. |

### 4. Rejected timesheets

| Item | Value |
| --- | --- |
| Tool | `G37S-REJ` |
| Quoted hours | 40 |
| Stored actual hours | 8 |
| Timesheets | One rejected timesheet, one entry of 8 hours |
| Expected quoted | 40 |
| Expected actual | 0 |
| Calculation | Rejected hours are excluded. |
| Procedure | Reject the timesheet. Confirm the status is rejected, not draft. |
| Pass | Card reads `Q 40h / A 0h`. Stored 8 is not shown. |

### 5. Mixed approved and unapproved timesheets

| Item | Value |
| --- | --- |
| Tool | `G37S-MIX` |
| Quoted hours | 60 |
| Stored actual hours | 99 |
| Timesheets | Approved entry 6 hours, plus a separate submitted entry 9 hours |
| Expected quoted | 60 |
| Expected actual | 6 |
| Calculation | 6 approved plus 0 from the submitted entry. |
| Procedure | Keep the second timesheet submitted. |
| Pass | Card reads `Q 60h / A 6h`. The 9 hours stay out of the actual. |

### 6. Multiple approved timesheets

| Item | Value |
| --- | --- |
| Tool | `G37S-MULTI` |
| Quoted hours | 20 |
| Stored actual hours | 0 |
| Timesheets | Approved entry 3 hours and a second approved entry 4 hours |
| Expected quoted | 20 |
| Expected actual | 7 |
| Calculation | 3 + 4 on approved timesheets. |
| Procedure | Use two timesheet records, both approved. |
| Pass | Card reads `Q 20h / A 7h`. |

### 7. Approval-status changes

| Item | Value |
| --- | --- |
| Tool | `G37S-FLIP` |
| Quoted hours | 15 |
| Stored actual hours | 15 |
| Timesheets | One entry of 5 hours. Start submitted, then set the timesheet to approved. |
| Expected quoted | 15 before and after |
| Expected actual | 0 while submitted, then 5 after approval |
| Calculation | The same entry moves from provisional to official. Quoted hours do not move. |
| Procedure | Record the card, change only the timesheet status, and record the card again. |
| Pass | First card `Q 15h / A 0h`. Second card `Q 15h / A 5h`. Quoted column stays 15. |

### 8. Missing quoted hours

| Item | Value |
| --- | --- |
| Tool | `G37S-NQ` |
| Quoted hours | null |
| Stored actual hours | 12 |
| Timesheets | One approved entry of 5 hours |
| Expected quoted | API and card show 0, because `_hours_metrics` uses `quoted_hours or 0` |
| Expected actual | 5 |
| Calculation | Approved 5. Null quoted is coerced to 0 for display. The database value stays null. |
| Procedure | Confirm the column is null, not numeric 0, before opening the board. |
| Pass | Card reads `Q 0h / A 5h`. Database `quoted_hours` is still null. Actual is 5, not 12. Record the card text in the evidence. |

### 9. Both quoted and actual hours

| Item | Value |
| --- | --- |
| Tool | `G37S-BOTH` |
| Quoted hours | 10 |
| Stored actual hours | 240 |
| Timesheets | One approved entry of 4 hours |
| Expected quoted | 10 |
| Expected actual | 4 |
| Calculation | Quoted stays 10. Official actual is 4. The stored 240 is ignored. |
| Procedure | Open the board and the workspace. |
| Pass | Card reads `Q 10h / A 4h`. Workspace actual is 4. Quoted column is still 10. Stored column is still 240. |

## Sign-off block

| Field | Entry |
| --- | --- |
| Tester role | |
| Tester states they did not implement the hours change | |
| Date | |
| Database file used | |
| Scenario results, 1 through 9 | |
| Failed scenario and evidence path, if any | |
| Overall | Pass only if all nine pass |

No signature is present. QA-001 remains open.
