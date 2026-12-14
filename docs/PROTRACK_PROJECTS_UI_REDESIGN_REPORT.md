# Projects UI redesign

Status: **PARTIAL**

Branch: `rca/shared-regression-recovery`  
HEAD at start of this pass: `42d2d6af8ac23536b0e9f9dff2787c047a849436`

## What changed

Opening Projects no longer leaves the main application for a separate dark screen. Users who can open the planning board see it inside the normal sidebar shell at `/projects`.

The board uses pearl-white cards, navy text, and thin borders. Each card shows:

- Project number, quoted hours, actual hours, milestone progress, and a thin progress bar on the left.
- Due date, Designer, and Surfacer on the right.
- The part description is not shown on the card. It remains on the Projects List and in Project Details.

Teams with no active projects are hidden. A team that only has On Hold work is hidden from the live board. Those projects stay in the Projects List. Team records are not deleted. The executive-wall API still returns empty team placeholders so the wall-monitor payload is unchanged. The page filters them out.

The dedicated `/planning-board` route remains for the Planning Board wall role. Its chrome is now light. That role still does not receive the full module sidebar, because the existing gate keeps that session on the monitor surface.

## Validation

`tests/test_planning_board.py` and `tests/test_sales_customer_directory.py` together: 19 passed on a temporary SQLite file. Those tests cover the wall API, including empty-team placeholders. They do not render the card layout.

In the isolated browser, `/projects` stayed inside the sidebar. The board was light and reported that teams without active work stay hidden. The disposable database had no projects, so a populated Designer/Surfacer card was not on screen.

## Remaining limitations

- Card layout with a real project was not exercised in the browser.
- The wall-monitor role still uses its own layout rather than the full sidebar.
- Late and Coming Up panels were restyled. Their calculations were not changed, and they were empty in the disposable database.
