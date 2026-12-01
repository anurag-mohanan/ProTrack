# Stage 2 projects workspace validation report

Date: 1 December 2026. Validation only. Production was not opened.

Status: **PARTIAL**

## A. Environment

- Branch: `rca/shared-regression-recovery`.
- Working tree: Stage 1 and Stage 2 edits are uncommitted. No commit was made during validation.
- Developer app: Vite at `http://localhost:5173`, API at `http://127.0.0.1:8000`.
- Database: `protrack.db` in this workspace. 24 projects. Read-only checks only. No project row was edited.
- Browser: Cursor browser, signed in as the existing developer admin on localhost. The Planning Board user is not in this database, so that role was not clicked.
- The local API process was restarted so the wall response included the new card fields. Startup printed the existing phase-71 index warnings. No migration was applied by this validation.

## B. Navigation

| Check | Result |
| --- | --- |
| Projects is the Engineering Operations entry | Pass. Sidebar shows Dashboard, Projects, Timesheets, Workload, Resource Planning, Calendar, Assistant. |
| Planning Board is not a second sidebar item | Pass. It is not in that list. |
| Other modules still present | Pass. Finance, Reports, HR, IT, Sales, and Administration links were still in the sidebar. |
| Projects opens the board for an admin | Pass after the correction below. The first click stayed on a blank `/projects?group_by=team` page. |
| View switch | Pass. Planning Board is selected on `/planning-board`. Projects List goes to `/projects?view=list` and shows the command center. |
| Deep link | Pass. Search wrote `search=2649` and the page stayed on the list. |
| Legacy `/planning-board` | Pass. The URL still loads the board. |
| Planning Board role | Not tested. That account is absent from this database. |

## C. Planning Board

Desktop, after the card correction, using live projects 2649 and 2650:

- Tool numbers 2649 and 2650 are fully visible.
- Part text is “Imported project 2649” and “Imported project 2650”.
- Customer is CMT.
- Designers are Sarath Babu S and Umesh Patil.
- Surfacer on 2650 is Logesh Perumal. Surfacer on 2649 is shown as `#VALUE! #VALUE!`. The project detail header for 2649 shows the surfacer as a dash. That value was not changed.
- Due date is 24-09-2026.
- Quoted hours are 210 and 190. Actual hours are 0.
- Milestone lines are `Milestones 4/7 · 57%` and `Milestones 3/7 · 43%`.
- The project detail for 2649 shows 7 milestones, 4 completed, and 57%. That matches the card and the existing milestone formula.
- Empty teams show “No live tools”.
- The second card sits at the bottom of the column and the column scrolls.
- The longest tool numbers in this database are six characters, such as `4276-M`. A long clipped tool number was not present on the visible cards.

Before the card correction, designer and surfacer text broke in the middle of words inside a three-column card. The card is now a single stack.

## D. Projects List

The switch opens the command center titled Projects. Create Project and Archived are present. Search for `2649` reduced the active count from 2 to 1 and showed that tool with quoted hours 210. The list stayed on `view=list`.

Sorting and the filter drawer were not operated. The grouped list does not show a separate pager on this screen, so pagination was not exercised.

## E. Functional tests

- Opening tool 2649 from the list opened `/projects/{id}?tab=milestones` with Edit, Archive, Delete, and the milestone grid.
- Returning to the board used the Planning Board control.
- Wall cards themselves are not links. That matches the previous board.
- No project was created, edited, or deleted.

## F. Responsive testing

Desktop width showed the full board header, three team columns, and readable cards.

The earlier 1280×800 screenshot looked clipped (“Room te”, “Sign”). That image was 1228 pixels wide while the page viewport was 1280, so the capture cut the right edge. DOM measurement at 1280×800 put Sign out at right 1264 and Room teams at right 1270, both inside the viewport, with `scrollWidth` 1280 and a hit on the right edge of each button. At 1440×900 both buttons stayed inside (Sign out right 1424, Room teams right 1430) and Room teams opened its dialog. No header CSS change was required. See `docs/STAGE_2_1_HEADER_LAYOUT_CORRECTION_REPORT.md`.

## G. Automated testing

- `tests/test_planning_board.py` and `tests/test_project_lifecycle.py`: **26 passed** (66.79s), then **26 passed** again (70.54s) during the header check.
- `npx tsc -b` in `frontend`: **exit 0**, including a rerun during the header check.

## H. Defects

1. **Blank Projects page.** For a user who can open the board, `/projects` returned the redirect and, in the same turn, wrote `group_by=team`. The redirect never completed and the page was empty. The URL sync now skips that write while the redirect is pending. Reloading `/projects` then landed on `/planning-board`.

2. **Unreadable card columns.** Names broke mid-word. Cards are now stacked so the tool number, part, customer, people, hours, and milestone line use the column width.

3. **“No plan” while a percent existed.** The first wall response, from the previous API process, had `progress_percent` but no milestone counts. The card said “no plan”. The label now shows the percent when counts are absent, and shows `completed/total` when the restarted API sends them.

Not changed: the `#VALUE!` surfacer string. The laptop header was remeasured and is not clipped in the page; the earlier image was a capture crop.

## I. Limitations

- Planning Board role navigation was not clicked.
- Filter drawer, sort, and list pagination were not clicked.
- The header screenshot tool crops to about 1228 pixels, so a picture of 1280 still cuts the last letters. Layout was confirmed from element bounds and hit-testing.
- The server at `192.168.20.254` was not used.
- No new automated browser test was added. The blank-page fix was confirmed by reloading `/projects` in the browser.

## J. Deployment

Production was not accessed or changed. The local API on port 8000 was restarted so this validation could read the current wall fields. The IIS site was not published.

## K. Final status

**PARTIAL**

The consolidated navigation, the default board, the list switch, search, project open, and the live card fields were checked in the developer browser. Two Stage 2 defects were corrected and rechecked. The header clip reported from the 1280 screenshot is a capture crop; Room teams and Sign out are inside the viewport at 1280 and 1440. The Planning Board role was not available in this database, so the workspace validation stays partial.
