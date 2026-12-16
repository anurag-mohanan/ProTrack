# Gate 37R independent QA closure

Status: **NOT VERIFIED**. QA-001 stays open.

## Why it is not closed

The approved-timesheet correction was implemented in this programme, in commit `c8d9404`, and the nine cases were executed by that same session during Gate 37. Gate 37R did not have a different tester.

No role or team assignment was available for a second tester. This report does not treat the earlier same-session run as independent approval.

## Cases still requiring a separate tester

| Case | Expected actual hours | Expected quoted hours |
| --- | --- | --- |
| No timesheets | 0 | Stored quoted hours |
| Submitted or draft only | 0 | Unchanged |
| Approved entries | Sum of those entries | Unchanged |
| Rejected entries | 0 | Unchanged |
| Approved plus submitted | Approved sum only | Unchanged |
| Several approved timesheets | Sum of all approved entries | Unchanged |
| Submitted, then approved | 0, then the approved sum | Unchanged |
| Quoted hours 0 | Approved sum | 0 |
| Quoted and approved hours | Approved sum | Stored quoted hours |

The authoritative filter is `official_entry_clause()`: non-deleted entries on an approved timesheet. The card must not display `Project.actual_hours` when that column disagrees with the approved sum.

## Other closure notes

- QA-010, the profile `useMemo` order, is in HEAD `8ae36cb`. ESLint no longer reports `rules-of-hooks`. That retest was not done by a separate person.
- The donut-chart reassignment fix is uncommitted. The file lints clean. It is not independently signed off.
- Help-desk create-and-read was repeated on the disposable manifest API in this gate. That is an API smoke test, not an independent sign-off of QA-001.
