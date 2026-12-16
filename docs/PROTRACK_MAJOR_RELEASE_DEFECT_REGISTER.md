# ProTrack major release defect register

Branch `cursor/customer-directory-search-since`. HEAD `29b9d79bad64969fb1d835048469435250a0fb3e`.

Open Critical: 0. Open High: 4. Open Medium: 3. Open Low: 0.

Gate 37 did not close any High defect. QA-001 is committed in `c8d9404` and the nine hour cases were reproduced, but independent human approval was not given. QA-007 had a SQLite rehearsal only. QA-010 was added for a profile hooks violation fixed in the working tree and not committed.

| ID | Module | Feature | Severity | Priority | Steps | Expected | Actual | Evidence | Suspected cause | Workstream | Fix | Retest | Regression |
| --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- |
| QA-001 | Projects | Quoted vs actual hours | High | P1 | Seed a project with `actual_hours` 240 and no approved timesheets. Open the Planning Board and the project workspace. | Both screens use the official approved-timesheet total. | Before the fix, the board showed 240h from the stored column and the workspace showed 0 hrs. | Gate 35S browser note. After the fix, wall API returned actual `0.0` and the card showed `Q 320h / A 0h`. | `executive_wall._hours_metrics` read `Project.actual_hours`. Detail uses `batch_calculate_hours`. | API / regression | Fixed in `app/services/ai/modules/executive_wall.py`. Team cards and attention cards pass the official total. | Session retest passed. See the retest report. Not a separate human tester. | `tests/test_planning_board.py`, `test_project_hours.py`, `test_actual_hours_status.py`, `test_timesheet_hour_definition.py`: 32 passed. Full suite 1573 passed. |
| QA-002 | Platform | Clean checkout | High | P1 | Check out `29b9d79` without untracked files and import `app.main`. | The commit starts. | `app/api/v1/api.py` includes `sales_opportunities`, and `app/api/v1/sales_opportunities.py` is untracked. | `git status` shows the module untracked. Gate 35 bare worktree raised `ImportError` before the file was copied in. | Required source was never committed. | Integration | Open. Do not delete the module. It has to be part of a release commit when the owner authorizes one. | Not retested as a clean tree in this gate. | Not run on a bare tree. |
| QA-003 | Frontend | ESLint | Medium | P2 | `npm run lint` in `frontend`. | Exit 0. | 157 errors, 57 warnings, exit 1. | Lint log, 16 Dec 2026. Dominant rules: `react-hooks/set-state-in-effect`, `react-refresh/only-export-components`. | Existing lint debt. This gate did not edit those files. | Regression | Open. A broad lint cleanup was not started. | Not retested. | n/a |
| QA-004 | Database | PostgreSQL readiness | High | P1 | Look for a local PostgreSQL server and run the lab tests. | Upgrade path proven on PostgreSQL. | Ports 5432 and 54329 closed. No `psql`. No `docker`. 17 pytest skips. | This gate’s port check and full suite. | No lab instance. Alembic `001` is PostgreSQL-only and is not the incremental upgrade path. | API / backend | Open. `PROTRACK_PHASE4` was not set. | Not retested. | SQLite suite passed and does not prove PostgreSQL. |
| QA-005 | Sales | Contact records | Medium | P2 | Compare customer-directory contacts with opportunity contacts. | One person store. | Directory edits `contacts`. Opportunity `primary_contact_id` references `sales_contacts`. | Models `app/models/models.py` `Contact` and `app/models/sales.py` `SalesContact`. | Two features were added on different tables. | Integration | Open. Not merged in this gate. | Not retested. | n/a |
| QA-006 | Sales | Opportunity activity link | Medium | P2 | Inspect the phase 121 schema sync. | `opportunity_id` is a foreign key. | PostgreSQL/SQLite sync adds the column and does not add a foreign key. | `app/db/phase121_sales_opportunity_schema_sync.py` | Schema sync predates the model FK. | API / backend | Open. No migration was applied. | Not retested. | n/a |
| QA-007 | Operations | Backup and restore | High | P1 | Rehearse backup and restore on a disposable database and record the result. | A restore returns the seeded rows. | No rehearsal was run. | No backup command was executed. | Release operations are not evidenced. | Integration | Open. | Not retested. | n/a |

## Gate 37R status

HEAD is now `8ae36cb`, not `c8d9404`. The profile hooks fix is in that commit. QA-001 stays open because no independent tester re-ran the nine cases. PostgreSQL and PostgreSQL backup stay blocked. ESLint on this HEAD is 156 errors and 57 warnings; the donut-chart reassignment was then removed in the working tree and that file lints clean. Residual debt is not accepted by the release owner.

| ID | Gate 37R status |
| --- | --- |
| QA-001 | Open. No independent tester. |
| QA-002 | Open. Clean `8ae36cb` still fails import. Manifest with the uncommitted permission export imports, serves `/health` 200, and the frontend build exits 0. |
| QA-003 | Open. 156 errors, 57 warnings. `rules-of-hooks` is gone. One immutability error was fixed in the working tree only. |
| QA-004 | Open. BLOCKED. Ports 5432 and 54329 closed. |
| QA-005 | Open. Plan unchanged. No merge. |
| QA-006 | Open. No migration. |
| QA-007 | Open for PostgreSQL. Prior SQLite rehearsal remains a separate PASS. |
| QA-010 | Fixed in `8ae36cb`. File no longer reports `rules-of-hooks`. Not retested by a separate person. |

## Gate 37 status

| ID | Gate 37 status | Evidence |
| --- | --- | --- |
| QA-001 | Open. Fix is in `c8d9404`. Same-session calculation retest passed. Independent approval not given. | Nine disposable cases. Approved hours matched. Submitted and rejected hours stayed at 0. Stored column values were ignored. |
| QA-002 | Open. Clean `c8d9404` still cannot import or build. A documented manifest can. | Bare import failed. Manifest import printed `import-ok`. Manifest API `/health` returned 200. Frontend build passed only after the uncommitted permission export was copied in. |
| QA-003 | Open. Inventory reproduced. One hooks error removed from the working tree. | 157 errors and 57 warnings across 111 files before the profile fix. `UserProfilePage.tsx` no longer reports `react-hooks/rules-of-hooks`. |
| QA-004 | Open. BLOCKED. | Ports 5432 and 54329 closed. No `psql`. No Docker. `PROTRACK_PHASE4` was not set. |
| QA-005 | Open. Remediation plan written. Tables were not merged. | `contacts` versus `sales_contacts` traced. |
| QA-006 | Open. Migration not written and not applied. | Phase 121 adds `opportunity_id` without a foreign key. |
| QA-007 | Open for PostgreSQL. SQLite rehearsal passed. | Restored counts matched. Restored API `/health` returned 200. |
| QA-010 | Fixed in the working tree only. Not committed. Same-session lint retest. | `frontend/src/pages/UserProfilePage.tsx`. Conditional `useMemo` moved above the loading return. |

## QA-010 Profile hooks order

| Field | Value |
| --- | --- |
| Module | Admin / profile |
| Severity | Medium |
| Steps | Open `UserProfilePage` while the profile query is loading. |
| Expected | Hooks run in the same order on every render. |
| Actual | `useMemo` for `passwordDirty` was called only after the loading return. |
| Evidence | ESLint `react-hooks/rules-of-hooks` at the old line 109. |
| Root cause | The memo sat below an early return. |
| Fix | Move the memo above that return. |
| Retest | File ESLint no longer reports `rules-of-hooks`. One pre-existing `set-state-in-effect` remains at line 66. |
| Regression | Full frontend lint was not rerun. No commit. |

## Not counted as defects

- QA and MDES have no product routes. Status is NOT IMPLEMENTED, not a failed test of an existing screen.
- The navy sidebar is the agreed application chrome.
- Invalid-login HTTP 422 seen in one malformed curl was not reproduced. A valid JSON body returned 401.
