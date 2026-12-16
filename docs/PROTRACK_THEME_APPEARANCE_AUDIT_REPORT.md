# ProTrack theme and appearance audit

Gate 35S. Branch `cursor/customer-directory-search-since`. HEAD `29b9d79bad64969fb1d835048469435250a0fb3e`.

Audit date: 16 December 2026. Evidence is from the current source plus a disposable browser session on Vite `127.0.0.1:5181` at 1440×900. A module is not marked PASS from its landing page alone unless the requirement is specifically about that landing or navigation.

## Counts

| Status | Count |
| --- | --- |
| PASS | 8 |
| PARTIAL | 5 |
| FAIL | 0 |
| NOT VERIFIED | 7 |

## Requirement status

| Requirement | Module / component | Status | Evidence | File paths | Recommended remediation |
| --- | --- | --- | --- | --- | --- |
| Projects uses the same light theme as the application shell | Projects / Planning Board | PASS | `/projects` body background `rgb(247, 248, 252)`, text `rgb(24, 43, 73)`. Cards are white with `#DCE5F1` borders. | `frontend/src/pages/ProjectsPage.tsx`, `frontend/src/pages/PlanningBoardPage.tsx`, `frontend/src/theme/prosohmColors.ts` | None. |
| Global sidebar is visible inside Projects | Application shell | PASS | At 1440px, `/projects` showed Engineering Operations, Projects, Finance, Sales → Customers, and the other section links beside the board. | `frontend/src/App.tsx`, `frontend/src/utils/permissions.ts` | None. Below the persistent-drawer breakpoint the sidebar is the existing Open navigation drawer. |
| Project cards contain only tool number, designer, completion, and Q vs A | Planning Board cards | PASS | Card text was `G35S-1`, Designer `Admin User`, `0%` Complete, `Q 320h / A 240h`. Customer, surfacer, milestone, and due date were absent. The card opened the existing workspace, which still shows those fields. | `frontend/src/pages/PlanningBoardPage.tsx` | None for the card. |
| Wall Monitor stays a separate light layout without the global sidebar | Wall Monitor | PASS | `/planning-board` showed Projects LIVE, Home, and Sign out. Engineering Operations was not on the page. The simplified card still rendered. | `frontend/src/layouts/PlanningBoardLayout.tsx`, `frontend/src/App.tsx` | None. |
| Empty teams are hidden without deleting records, and reappear when assigned | Planning Board | PASS | Empty Team was absent while Active Team held the project. After the disposable project was moved onto Empty Team, Empty Team appeared and Active Team disappeared. API placeholder behaviour was not changed; `tests/test_planning_board.py` passed (15). | `frontend/src/pages/PlanningBoardPage.tsx` (`teamHasActiveProjects`) | None. |
| On Hold and historical projects remain accessible | Projects List | PARTIAL | `/projects?view=list` stayed in the shell and listed `G35S-1`. `/projects/archived` still exists. No on-hold or archived row was opened in the browser. | `frontend/src/pages/ProjectsPage.tsx`, `frontend/src/App.tsx` | Seed an on-hold project and an archived project and click both from Projects List. |
| Finance has Analytics and Predictive Intelligence as children | Finance navigation | PASS | Expanding Finance showed Analytics `/analytics` and Predictive Intelligence `/predictive`. They are not separate top-level siblings. | `frontend/src/utils/permissions.ts` (`getOperationsSectionNavItems`) | Open both child pages in a later visual pass. This row is the navigation requirement only. |
| Sales remains a customer-directory experience | Sales | PASS | Sidebar Sales contains Customers `/sales/customers` only. The page loaded and its text did not include Pipeline. | `frontend/src/utils/permissions.ts` (`listSalesWorkspaceViews`), `frontend/src/pages/admin/SalesCustomersPage.tsx` | None for navigation. Drawer and column styling were not re-opened in this gate. |
| No duplicate or inconsistent top-level navigation | Sidebar | PASS | Visible sections had one Projects link and one Customers link. Finance children are nested. No second Projects landing was introduced. | `frontend/src/utils/permissions.ts` | None. |
| Shared controls use Pearl Futuristic styling | Tokens and shared chrome | PARTIAL | Surfaces, navy type, thin borders, and the blue accent are in the shared tokens. Leftover teal hover, selected, and sidebar-active washes were changed to `rgba(40, 120, 229, …)`. Dialogs, tables, and drawers in every module were not opened. | `frontend/src/theme/prosohmColors.ts`, `frontend/src/theme/designTokens.ts` | Review shared dialogs and tables module by module. Do not treat this row as full visual compliance. |
| Dashboard appearance | Dashboard | PARTIAL | Landing used the pearl shell and still showed a project summary with customer and status. That summary is not the planning-board card. Interior widgets were not all inspected. | Dashboard route `/dashboard` | Inspect the remaining dashboard widgets before calling the module compliant. |
| Projects List appearance | Projects List | PARTIAL | The list is still the existing command-center record view inside the pearl shell. It was confirmed reachable, not restyled field by field. | `frontend/src/pages/ProjectsPage.tsx` | Leave it as the secondary record view unless a later gate restyles that screen. |
| Finance pages beyond navigation | Finance | PARTIAL | Child links were confirmed. Quote, overview, and receivables panels were not opened in this gate. Prior finance label work is still an unstaged working-tree change and was not edited. | `frontend/src/components/finance/` | Visual pass of Finance, Analytics, and Predictive pages. Do not mix that pass with the unstaged FX label work. |
| Analytics | Analytics | NOT VERIFIED | Link `/analytics` is present. The page was not opened. | `frontend/src/utils/permissions.ts` | Open `/analytics` under an analytics-capable user. |
| Predictive Intelligence | Predictive Intelligence | NOT VERIFIED | Link `/predictive` is present. The page was not opened. | `frontend/src/utils/permissions.ts` | Open `/predictive`. |
| HR | HR | NOT VERIFIED | Sidebar links HR, Performance, Engineering Skills, Organization Chart, and Help Desk were visible. None of those pages were opened. | `frontend/src/utils/permissions.ts` | Open each HR route. |
| IT | IT | NOT VERIFIED | Sidebar links for IT Dashboard, assets, requests, software, reports, and administration were visible. None were opened. | `frontend/src/utils/permissions.ts` | Open each IT route. |
| QA | QA | NOT VERIFIED | No `/qa` route, nav label, or page was found. | `frontend/src/App.tsx` | Do not invent a QA screen. Add one only if a later gate defines it. |
| MDES | MDES | NOT VERIFIED | No MDES route or nav label was found. Future Modules is present and collapsed. | `frontend/src/App.tsx` | Do not invent an MDES screen. |
| Admin | Admin | NOT VERIFIED | System Administration `/admin/dashboard` was visible and not opened. | `frontend/src/utils/permissions.ts` | Open the admin dashboard and one settings form. |

## Confirmed inconsistency fixed in this gate

`frontend/src/theme/prosohmColors.ts` still described a teal primary and used `rgba(26, 188, 156, …)` for hover, selected, and sidebar-active states while `primary.main` is `#2878E5`. Those three washes and the file comment now use the blue accent. No module business logic was changed.

## Not changed

Sales, Finance, opportunity modules, the HTTP 409 handler, and the finance regression test were not edited. The navy sidebar is the agreed application chrome, not a defect.
