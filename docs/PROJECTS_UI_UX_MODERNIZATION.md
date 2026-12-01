# Projects UI modernization

The Projects workspace was tightened toward the Planning Board’s scan line. Project status rules, health, hours, permissions, and filters were not recalculated.

## Changes

- Stream selection is a single chip row. The same all/toggle behaviour remains. Labels still include the stream name and active count.
- KPI tiles are shorter. They still apply the existing quick filters.
- Project rows are one scan line plus a caption: tool number, part description, customer, stage, hold, progress percent, designer and surfacer, quoted/actual hours, and due date. Overdue dates use the existing `isOverdueProject` check. Health is still the left border colour.
- Rows have a minimum width of 720px. Narrow viewports scroll the board sideways instead of wrapping columns into a broken grid.
- Team section headers and spacing are smaller.
- The project workspace tool number is 16px, the header is shorter, and overview panels sit closer together. Tabs, milestones, team, timesheets, files, and activity are the same components.
- The project form drawer is 760px wide. Its sections use a density context so only this form gets tighter headers and field gaps. Required fields and save behaviour are unchanged. Other forms that use `CollapsibleFormSection` stay on the previous padding.

## Reused

`ProjectTeamCommandCenter`, `ProjectBoardList`, `ProjectKpiBar`, `ProjectSearchBar`, `ProjectFilterPanel`, `ProjectQuickFilterStrip`, `ProjectClassificationFilterStrip`, `ProjectWorkspace`, `ProjectFormDialog`, and the command-center filter helpers.

- The Projects header includes a List / Planning Board switch when the signed-in user can open the wall. The wall header includes a Projects button when the user can open Projects. The wall itself was not rebuilt.
- The command-center list is the compact scan table. A second table layout was not added.

## Not changed

Project create/update APIs, ID generation, health, milestone workflow, quoted and actual hours, permissions, customer links, documents, and history.

## Validation

The frontend was reviewed in code. The app was not opened in a browser for this pass, so screenshot comparison was not done. Treat visual sign-off as partial until someone uses the Projects page, a project workspace, and the create/edit drawer on a desktop and a narrow window.

## Remaining

- The wall Planning Board and the command center stay on separate routes. The header switch moves between them. View choice is not stored, because the existing preference only covers list, card, and grouped layouts, and those layouts are no longer separate screens.
- Column chooser was not added. The default columns are the scan line above.
- Milestone grids inside a project were left as they are, apart from the tighter overview stack.
