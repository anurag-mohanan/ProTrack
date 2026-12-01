# Projects UI audit

Inspected the Projects command center, the wall Planning Board, the project workspace, and the create/edit drawer. No business rules were changed during the audit.

## What was reviewed

- `frontend/src/pages/ProjectsPage.tsx` — command center header, filters, KPI bar, classification chips, quick filters, team sections.
- `frontend/src/components/projects/command-center/ProjectBoardList.tsx` — the project rows.
- `frontend/src/components/projects/command-center/ProjectStreamCards.tsx` — stream selector.
- `frontend/src/components/projects/command-center/ProjectKpiBar.tsx` and the two chip strips.
- `frontend/src/components/projects/command-center/ProjectTeamCommandCenter.tsx` — team panels.
- `frontend/src/pages/PlanningBoardPage.tsx` — the dense wall (`RAIL_ROW_PX = 42`).
- `frontend/src/components/projects/workspace/ProjectWorkspace.tsx` and `ProjectWorkspaceCompactHeader.tsx`.
- `frontend/src/components/projects/ProjectFormDialog.tsx` and `CollapsibleFormSection`.

The wall Planning Board is a separate route (`/planning-board`). It is a read-only monitor, not the project list. Its useful principle is a short row: identifier, title, people, status, and due date on one line. The command center already had a board, but each row was three lines tall and the page stacked several filter bands above it.

## Findings

- Stream choices were tall cards with 28px icons, padding, and a shadow. They used a full row of vertical space before any project appeared.
- The sticky toolbar then stacked a search row, KPI cards, a classification strip, and a status strip. Useful, but four bands before the list.
- Project rows led with the stage and classification chips. The part description, which is what people scan for, was not the title.
- Hours and progress each occupied their own stacked block, so a row was roughly three times the wall row height.
- Team panels used a large subtitle, a 4px rail, and `mb: 2` between teams.
- The project workspace tool number was 22px, with a separate action row under the header and `gap: 2` between overview panels.
- The project form drawer was 640px wide, with section headers at `py: 2` and `spacing: 2.5` inside every group. Fields and rules were already grouped. The padding was the problem.
- Status colour was already tied to existing health (`green` / `yellow` / `red`) and execution status. Due-date overdue logic already exists in `isOverdueProject`.
- Shared pieces: `PageContainer`, `FilterToolbar`, `CollapsibleFormSection`, `FormDrawer`, permissions helpers, and `projectCommandCenter` filters. Those calculations must stay shared.

## What was not a visual problem

Search, KPI clicks, classification, quick filters, archive, edit, and hold actions already exist and are wired to the current filter model. Rebuilding them would risk the filter behaviour.
