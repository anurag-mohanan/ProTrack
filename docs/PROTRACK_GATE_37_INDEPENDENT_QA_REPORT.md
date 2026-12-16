# Gate 37 independent QA report

Planning Board Q vs A status: **NOT VERIFIED** as independent approval.

The correction was written in the same programme that is now checking it. These cases show that the committed function matches the approved-timesheet rule. They are not a separate tester’s sign-off. QA-001 stays open.

## Authoritative rule

`docs/PROTRACK_TIMESHEET_HOUR_DEFINITION.md` and `official_entry_clause()` count non-deleted entries on **approved** timesheets only. Submitted, draft, and rejected entries are not actual hours. Quoted hours stay on `Project.quoted_hours`.

The card path is `_hours_metrics(project, batch_calculate_hours(...).actual)` in `app/services/ai/modules/executive_wall.py`, which is in HEAD `c8d9404`.

## Cases

Disposable SQLite. Each project also had a stored `actual_hours` value that disagreed with the timesheets, to show the card does not read that column.

| Case | Timesheets | Quoted | Stored column | Official / card actual | Result |
| --- | --- | --- | --- | --- | --- |
| No timesheets | none | 320 | 240 | 0 | PASS |
| Pending only | submitted 4h | 100 | 50 | 0 | PASS |
| Approved | approved 6.5h | 80 | 1 | 6.5 | PASS |
| Rejected | rejected 8h | 40 | 12 | 0 | PASS |
| Mixed | approved 6h and submitted 9h | 60 | 9 | 6 | PASS |
| Multiple approved | approved 3h and approved 4h | 30 | 2 | 7 | PASS |
| Approval change | submitted 5h, then status set to approved | 15 | 7 | 0, then 5 | PASS |
| No quoted hours | approved 5h | 0 | 99 | actual 5, quoted 0 | PASS |
| Quoted and actual | approved 4h | 10 | 3 | quoted 10, actual 4 | PASS |

No formula was changed in this gate.

## Route audit

Recorded in the stabilization report. Admin only. Nine previously unopened routes rendered. QA and MDES remain **NOT IMPLEMENTED**. Creating tickets, running reports, transferring people, and signing in as a non-admin user were not done.

## ESLint correctness check

`UserProfilePage` called `useMemo` after a loading return. That was fixed in the working tree and the file no longer reports `react-hooks/rules-of-hooks`. The rest of the 157-error inventory was not cleared. See the defect register, QA-010.
