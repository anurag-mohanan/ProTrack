# ProTrack major release retest report

Same session performed the fix and the retest. There is no separate QA assignee. A defect is not treated as independently closed by another person.

## QA-001 Quoted versus actual hours

Implementation:

- `app/services/ai/modules/executive_wall.py`
- `_hours_metrics` accepts an official actual total.
- Team-live cards and attention cards call `batch_calculate_hours`.
- Quoted hours stay on `Project.quoted_hours`.
- A missing official total is not replaced with a second invented figure beyond the existing calculator, which returns 0 when no approved timesheet entries exist.

Retest evidence:

1. Disposable API on `protrack_gate36_browser.db`. Project `G35S-1` was stored with actual hours 240 and no timesheets.
2. `GET /api/v1/ai/executive-wall` returned quoted `320.0` and actual `0.0` for that tool.
3. Browser card text at `/projects`: `G35S-1 Designer Admin User 0% Complete Q 320h / A 0h`.
4. Automated retest on `protrack_gate36_board.db`: `tests/test_planning_board.py`, `tests/test_project_hours.py`, `tests/test_actual_hours_status.py`, `tests/test_timesheet_hour_definition.py` — **32 passed**, 0 failed, 66.16 s.
5. Full tree suite on `protrack_gate36_full.db` — **1573 passed, 17 skipped, 0 failed**, 3805.13 s.

Regression status: passed for the automated suite on SQLite. Not retested on PostgreSQL.

Fix status: fixed in the working tree. Not committed.

Closure: closed for this working tree on SQLite evidence only. It remains uncommitted, so it is not in HEAD `29b9d79`.

## QA-002 through QA-007

No code fix was made. Retest status: not run. They stay open.

| ID | Why it was not changed |
| --- | --- |
| QA-002 | Committing the opportunity modules was not authorized. Deleting them would stop the app. |
| QA-003 | 157 lint errors are spread across existing files. A broad cleanup was out of scope. |
| QA-004 | No PostgreSQL server was available. No migration was applied. |
| QA-005 | Merging the two contact tables would be a data-model change, not a narrow fix. |
| QA-006 | Adding a foreign key needs a migration, which this gate forbids. |
| QA-007 | No backup rehearsal was performed, and none was invented. |

## Commands that were not a retest failure

Disposable API port 8102 and Vite port 5182 were stopped after the browser pass. A later process exit of 4294967295 from that stop is a shutdown, not a failed test.
