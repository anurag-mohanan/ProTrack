# IT Operations review

Phase A audit only. No asset or license behaviour was changed.

## Existing functionality audited

Sidebar (`IT_SECTION_NAV`) is already a short list. In-page tabs cover the rest (`itAreaTabConfig.ts` is referenced by the nav comment):

| Sidebar | Path | Also highlights |
| --- | --- | --- |
| IT Dashboard | `/it` | |
| Assets & Inventory | `/it/assets` | inventory, virtual seats, allocation, workstation packages, maintenance, returned assets, accounts |
| Requests | `/it/requests` | |
| Software & Licenses | `/it/software` | |
| Reports | `/it/reports` | |
| Administration | `/it/settings` | master data, data import, networks, computers |

Additional routes exist and are meant to be reached as views, not as extra sidebar rows: `/it/computers`, `/it/networks`, `/it/service`, `/it/admin`, `/it/suppliers`, `/it/data-import`.

Asset soft-delete, assignment, return, and software install/uninstall remain in `it_operations` services. This review does not propose lifecycle changes.

## Usability problems

- IT Reports is a module-local report entry while Operations already has Reports & Analytics. IT staff need the reports; other report users should not have to open IT Operations to find them.
- Administration visibility is broad: the nav item is visible when the user can manage settings, manage imports, **or** merely view IT operations. Viewers can be shown an Administration entry. Whether the page then blocks writes was not clicked. The sidebar test is wider than “administrators only”.
- Assets & Inventory collapses many lifecycles into one item. That is the right direction. The risk is a long tab strip (assets, inventory, seats, allocation, packages, maintenance, returns, accounts). This audit did not measure tab overflow on a laptop width.

## Duplicate functionality

- Requests overlap Help Desk conceptually (both are ticket-like). They are different APIs (`/it/requests` versus `/help-desk`). Do not merge the data stores. A nav label that says both are “requests” will confuse people. Keep the IT name specific: IT requests.
- Networks and computers are under Administration active-paths and also have their own routes. That is tab grouping, not a second inventory.

## Tables and cards

IT list pages use the shared grid patterns elsewhere. No IT-only table framework was found. Column-width problems should be handled in the cross-platform table standard, not a new IT grid.

## Proposed consolidation

Keep the six-item IT sidebar. Remove IT Reports as a required sidebar row once those reports are linked from the central hub, and leave a short “Reports” link inside the IT dashboard for staff who live in the module. Narrow the Administration item to settings/import permissions, not every IT viewer.

Do not change assignment, return, import, or license state machines.

## Permission issues

`SPECIAL_VIEW_IT_REPORTS` and `canViewItOperations` both reveal Reports. `canViewItOperations` also reveals Administration. That is the main permission-usability defect found.

## Risks

Hiding `/it/reports` without a hub link removes the only report door for IT managers.

## Priority

Priority 3, except the Administration visibility rule, which is Priority 2 if viewers can open destructive import screens. Not confirmed in the browser.

## Dependencies

Reports hub permissions. IT view versus manage specials.
