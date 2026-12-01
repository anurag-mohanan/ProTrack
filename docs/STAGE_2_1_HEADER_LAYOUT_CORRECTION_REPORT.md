# Stage 2.1 header layout correction report

Date: 1 December 2026. Developer environment only. Production was not opened.

Status: **PASS**

## Root cause

The application header does not clip “Room teams” or “Sign out” at 1280×800.

The screenshot that showed “Room te” and “Sign” is 1228×507 pixels. At the same moment `window.innerWidth` was 1280 and `document.documentElement.scrollWidth` was 1280. The capture canvas is narrower than the emulated viewport, so the last ~52 pixels of the page are missing from the image. That crop, not CSS, cut the button labels.

Measured on `http://localhost:5173/planning-board`, signed in as the developer admin:

| Viewport | Sign out right edge | Room teams right edge | Page scroll width | Clipped |
| --- | --- | --- | --- | --- |
| 1280×800 | 1264 | 1270 | 1280 | No |
| 1440×900 | 1424 | 1430 | 1440 | No |

At 1280, `elementFromPoint` on the right edge of each button hit that button. Walking ancestors found no overflow rectangle cutting either control. A longer room-status string did not move Room teams (right edge stayed 1270).

The header already wraps (`flexWrap: 'wrap'` on the board action row and the layout toolbar). Sign out is the last toolbar button and calls `logout()`. Room teams opens the existing room-display dialog.

## Files changed

No application source, schema, or data file was changed.

Documentation only:

- `docs/STAGE_2_1_HEADER_LAYOUT_CORRECTION_REPORT.md` (this note)
- `docs/STAGE_2_PROJECTS_WORKSPACE_VALIDATION_REPORT.md` (header finding updated)

## Browser checks

1280×800:

- Room teams fully inside the viewport and clickable.
- Sign out fully inside the viewport and clickable. Sign out was not activated, because that would end the session.
- Home, Planning Board, and Projects List stayed inside the viewport.
- No horizontal page overflow (`scrollWidth` equals `innerWidth`).

1440×900:

- Same controls inside the viewport.
- Room teams opened the dialog “Room display teams…” with Cancel and “Save for this display”.
- Cancel closed the dialog. No room selection was saved.
- Projects workspace remained the Planning Board. Sidebar was not altered.

## Regression

- `npx tsc -b` in `frontend`: exit 0.
- `tests/test_planning_board.py` and `tests/test_project_lifecycle.py`: 26 passed (70.54s).
- No project calculation, lifecycle, milestone, status, or permission code was edited.
- No database migration. No project row was edited.

## Limitations

- A screenshot of this viewport will still look cropped, because the capture is ~1228 pixels wide. Bounds and hit-testing are the evidence that the controls are visible.
- Sign out was not clicked.
- The Planning Board role account is still absent from this database.
- Production (`192.168.20.254`) was not used.
