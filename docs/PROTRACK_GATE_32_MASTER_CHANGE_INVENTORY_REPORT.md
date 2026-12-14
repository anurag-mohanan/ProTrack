# ProTrack Gate 32 — Master Change Inventory and Commit Plan

**Gate status: PASS** (inventory only)

**Commit recommendation: PARTIAL**

This gate inspected the working tree and prepared a commit sequence. It did not stage, unstage, commit, or edit any existing file. The recommendation is PARTIAL because several groups still need a fresh isolated test run, and some files should stay out of the redesign commits.

Facts below come from `git status`, `git diff`, and file reads on 2026-12-11. Older gate reports are evidence of past reviews, not of the current HEAD.

## 1. Executive summary

The branch is `rca/shared-regression-recovery` at `42d2d6af8ac23536b0e9f9dff2787c047a849436`. The index is empty. The worktree is dirty: 29 tracked modifications and 20 untracked files.

The dirty tree is not one redesign. It contains:

- Pearl theme tokens, the Projects board inside the normal shell, team hiding, and the light wall-monitor chrome.
- Finance navigation that nests Analytics and Predictive Intelligence under Finance.
- A restored finance regression test, plus separate finance status-label changes.
- An uncommitted Sales opportunity pipeline that HEAD already imports.
- A deferred HTTP 409 delete handler.
- An active-only change in the sales allocation portfolio.
- Generated and machine-local artifacts.
- Historical gate reports whose recorded HEAD is no longer current, plus the Phase 31 QA report.

Do not commit the tree as one change. Six groups are reasonable future commits. Four groups should be held. Generated files should be excluded.

## 2. Actual repository state

| Item | Fact |
| --- | --- |
| Root | `C:\Users\anumoh\Documents\Coding\ProTrack` |
| Branch | `rca/shared-regression-recovery` |
| Upstream | `origin/rca/shared-regression-recovery`, ahead 21 |
| HEAD | `42d2d6af8ac23536b0e9f9dff2787c047a849436` |
| Subject | Add new fields to Customer and Contact models, enhance sales navigation, and update permissions |
| Author / date | Anurag Mohanan, 2026-12-11 10:24:45 +0530 |
| Index | Empty. `git diff --cached --stat` produced no output. |
| Worktree | Dirty |
| Tracked modifications | 29 |
| Untracked files | 20 |
| Renames / staged adds / staged deletes | None |

`PROTRACK_PHASE4` does not appear in the diff. No migration file is modified.

## 3. Full changed-file inventory

Diff stat: 281 insertions, 119 deletions, plus two binary files. Every tracked change is unstaged.

### Redesign — shared theme

| Path | What changed | Kind | Independent? |
| --- | --- | --- | --- |
| `frontend/src/theme/prosohmColors.ts` | Background `#F7F8FC`, text `#182B49` / `#68758B`, border `#DCE5F1`, primary `#2878E5`. Sidebar navy is unchanged. | Application | Yes, but every themed screen inherits it. |
| `frontend/src/theme/designTokens.ts` | Semantic primary `#2563eb` to `#2878E5`. | Application | Same as the color file. |

### Redesign — Projects and wall monitor

| Path | What changed | Kind | Independent? |
| --- | --- | --- | --- |
| `frontend/src/pages/ProjectsPage.tsx` | Removes the redirect to `/planning-board`. Renders `PlanningBoardPage` inside the normal page. | Application | Needs `PlanningBoardPage`. |
| `frontend/src/pages/PlanningBoardPage.tsx` | Light card colors, number-only card, Designer and Surfacer on the right, `teamHasActiveProjects` filter, light view switch, room save stays on the current path. | Application | One file covers layout, cards, and team visibility. Do not split it. |
| `frontend/src/layouts/PlanningBoardLayout.tsx` | Wall-monitor chrome from dark slate to pearl white and navy text. No sidebar added. | Application | Pairs with the board page. |

### Redesign — Finance navigation

| Path | What changed | Kind | Independent? |
| --- | --- | --- | --- |
| `frontend/src/utils/permissions.ts` | Drops top-level `/analytics` and `/predictive`. Attaches them as Finance children. Users without Finance get one fallback item. | Application | Needs the sidebar change to render children. |
| `frontend/src/components/layout/AppSidebar.tsx` | Operations items render with `ITNavGroup` instead of a flat `NavButton`. | Application | Required for the Finance children. |

### Finance labels and restored test (not the redesign)

| Path | What changed | Kind | Independent? |
| --- | --- | --- | --- |
| `tests/test_finance_currency_rollup.py` | Restores `test_unconverted_quote_is_omitted_from_fy_and_cockpit_totals` (58 lines). | Test | Does not depend on the label files. Line endings are LF; Git warns they will become CRLF when Git next writes the file. |
| `app/services/finance/dashboard_service.py` | Adds `totals_status` and `incomplete_reason` on the quote billing summary. | Application | Pairs with the overview panel. |
| `app/services/finance/receivables_service.py` | Same two keys on receivables aging. | Application | Pairs with the quotes panel. |
| `frontend/src/components/finance/FinanceFyTurnoverSection.tsx` | Cash-collected subtitle says totals are incomplete when quotes are excluded. | Application | Display only. |
| `frontend/src/components/finance/FinanceOverviewPanel.tsx` | Awarded-value subtitle uses the same incomplete wording. | Application | Display only. |
| `frontend/src/components/finance/FinanceQuotesPanel.tsx` | Warning copy says INR totals are incomplete and were not counted as zero. | Application | Display only. |

### Sales opportunities (HEAD already imports the missing modules)

| Path | What changed | Kind | Independent? |
| --- | --- | --- | --- |
| `app/core/access_control.py` | Adds `export_sales_opportunities` and grants it on the Director of Sales default set. | Application | Required with the opportunity API. |
| `frontend/src/config/accessControl.ts` | Same special, plus its label. | Application | Matches the backend constant. |
| `app/models/sales.py` | Nullable `opportunity_id` foreign key on `SalesAccountActivity`. | Application | Requires the opportunity table. |
| `app/services/master_data_delete_service.py` | Customer delete is blocked by a sales-opportunity count. | Application | Imports the untracked model. |
| `app/services/sales_work_queue_service.py` | Summary adds opportunity follow-up counts. | Application | Imports the untracked service. |
| `app/services/sales_work_service.py` | Activity type `opportunity`. | Application | Small, belongs with the pipeline. |
| `frontend/src/api/salesWorkQueue.ts` | Optional opportunity count fields. | Application | Matches the queue service. |
| `frontend/src/pages/admin/SalesWorkQueuePage.tsx` | Prints those counts. The customer-first nav no longer links this page. | Application | Harmless if the route stays redirected. |
| `frontend/src/components/customers/CustomerSalesSection.tsx` | Renders committed `OpportunityAccountSummary`. | Application | That component imports the untracked API client. |
| `frontend/src/components/sales/SalesWorkspaceHeader.tsx` | Subtitle now says “pipeline”. | Application | Copy only. The current Sales menu does not show a pipeline. |

### Held behavior that is not the redesign

| Path | What changed | Kind | Independent? |
| --- | --- | --- | --- |
| `app/api/v1/router_factory.py` | CRUD delete catches `IntegrityError` and returns HTTP 409 with an archive message. | Application | Single concern. Changes delete behavior for every router built here. Previously deferred. |
| `app/services/sales_allocation_service.py` | Portfolio query keeps only `Customer.is_active`. | Application | Single concern. Hides inactive customers from allocation. Not part of the board or directory redesign. |

### Do not commit

| Path | What changed | Kind |
| --- | --- | --- |
| `app/api/v1/__pycache__/router_factory.cpython-313.pyc` | Compiled output, 12168 to 12579 bytes. The file is tracked even though most `__pycache__` entries are ignored. | Generated |
| `sync.ffs_db` | Binary, 808722 to 814615 bytes. Local FreeFileSync database. | Operational |
| `data/health_history.json` | Two more local health samples, 2026-12-01 and 2026-12-02. | Operational |
| `docs/IT_IMPORT_RESULT.md` | Generated timestamp only, `2026-11-27` to `2026-12-02`. | Generated |

## 4. Untracked-file inventory

### Source required by the current HEAD

Committed `app/api/v1/api.py` includes `sales_opportunities.router`. Committed `app/main.py` calls `ensure_phase121_sales_opportunity_foundation` on startup. Committed `OpportunityAccountSummary.tsx` imports `frontend/src/api/salesOpportunities.ts`. Those modules are not in HEAD. A clean checkout of `42d2d6a` cannot import them. The working tree supplies:

| Path | Size | Purpose |
| --- | --- | --- |
| `app/models/sales_opportunity.py` | 3880 | `sales_opportunities` and `sales_opportunity_events` |
| `app/db/phase121_sales_opportunity_schema_sync.py` | 1401 | Startup create/alter, not an Alembic revision |
| `app/services/sales_opportunity_service.py` | 28898 | Pipeline, forecast, handoff, export |
| `app/api/v1/sales_opportunities.py` | 10098 | `/sales/opportunities` routes |
| `frontend/src/api/salesOpportunities.ts` | 4500 | Client used by the committed account summary |
| `tests/test_sales_opportunities.py` | 13984 | API tests for that service |

### Source that is not routed

`frontend/src/pages/admin/SalesPipelinePage.tsx` (21902) and `frontend/src/components/sales/OpportunityLookupField.tsx` (2432) are only referenced by each other. `git grep` found no `SalesPipelinePage` import in HEAD `App.tsx` or `permissions.ts`. The committed Sales experience redirects pipeline routes to Customers. These two files are leftover UI, not part of the current screen.

### Reports

| Path | Size | What it records |
| --- | --- | --- |
| `docs/PROSOHM_GATE_2_17_CLEAN_COMMIT_VALIDATION.md` | 7253 | Validation of `562a8bf`, not of current HEAD |
| `docs/PROSOHM_GATE_2_18_HEAD_RECONCILIATION.md` | 9252 | Compares `562a8bf` with `5fe739c` |
| `docs/PROSOHM_GATE_2_19_REGRESSION_TEST_RESTORATION.md` | 4472 | Restored test on top of `5fe739c` |
| `docs/PROSOHM_GATE_2_20_FINAL_COMMIT_REVIEW.md` | 3689 | Says the test is ready while HEAD is `5fe739c`. That HEAD is stale. |
| `docs/PROSOHM_SALES_PHASE_24_IMPLEMENTATION_REPORT.md` | 13077 | Opportunity implementation notes |
| `docs/PROSOHM_SALES_PHASE_24_1_COMPLETION_REPORT.md` | 6229 | Phase 24.1 notes |
| `docs/PROSOHM_SALES_PHASE_24_1_POSTGRES_FK_ASSESSMENT.md` | 3596 | Proposed PostgreSQL FK. Not applied. |
| `docs/PROTRACK_MASTER_UI_UX_REDESIGN_REPORT.md` | 3087 | Redesign marked PARTIAL at this same HEAD |
| `docs/PROTRACK_PROJECTS_UI_REDESIGN_REPORT.md` | 2053 | Projects marked PARTIAL |
| `docs/PROTRACK_SALES_CUSTOMER_DIRECTORY_REDESIGN_REPORT.md` | 1454 | Directory marked PARTIAL; the directory itself is already in HEAD |
| `docs/PROTRACK_FINANCE_NAVIGATION_CONSOLIDATION_REPORT.md` | 1046 | Navigation marked PASS |
| `docs/PROTRACK_PHASE_31_VISUAL_QA_COMPLETION_REPORT.md` | 15225 | Later visual QA marked PASS for the checks it lists |

Phase 31 is the later QA note. The earlier redesign reports still say PARTIAL. Both can be true for different checklists. Do not treat the older reports as the current acceptance record, and do not edit them in a later commit without saying which checklist changed.

### Ignored artifacts observed, not a full ignore listing

Ignored and not part of any commit: `.env.development`, `.pytest_cache/`, `.ruff_cache/`, `Backups/`, and the bulk of `__pycache__`. `.env.development` was not opened. The tracked `router_factory` bytecode and `sync.ffs_db` are the exceptions that still show up as modifications because they are already in Git.

## 5. Logical change groups

### Group A — Pearl tokens

- Paths: `frontend/src/theme/prosohmColors.ts`, `frontend/src/theme/designTokens.ts`
- Summary: Shared pearl palette. Sidebar color is unchanged.
- Depends on: nothing.
- Risk: Low. Every module that uses these tokens changes color.
- Evidence: Phase 31 looked at Projects, Customers, Predictive, and the wall on this worktree. It did not walk HR, IT, or QA screen by screen.
- Ready: yes, as a small first commit, with that visual scope stated.
- Message: `Use the pearl palette on shared surfaces`

### Group B — Projects board and wall monitor

- Paths: `frontend/src/pages/ProjectsPage.tsx`, `frontend/src/pages/PlanningBoardPage.tsx`, `frontend/src/layouts/PlanningBoardLayout.tsx`
- Summary: Board stays in the application shell. Cards show the project number, hours, and milestones on the left and Designer, Surfacer, and due date on the right. Teams with no active work are hidden in the UI. The wall route stays a separate light layout.
- Depends on: Group A only for the intended colors. It compiles without A.
- Risk: Low. `PlanningBoardPage.tsx` mixes colors, card layout, and the team filter. Those hunks are one screen. Splitting the file would not produce a reviewable intermediate page.
- Evidence: Phase 31 browser pass on a disposable database, including the wall-monitor login. Planning-board tests passed in that same pass (19 tests together with the customer-directory file). Those tests were not re-run in this gate.
- Ready: yes, after the owner accepts that this commit is the whole board change.
- Message: `Show the planning board inside the application shell`

### Group C — Finance navigation

- Paths: `frontend/src/utils/permissions.ts`, `frontend/src/components/layout/AppSidebar.tsx`
- Summary: Analytics and Predictive Intelligence become Finance children. Direct routes stay. A user without Finance still gets one combined entry. The sidebar renders operation children.
- Depends on: nothing in the other groups. The two files depend on each other.
- Risk: Low. `permissions.ts` in this diff is only that navigation change.
- Evidence: Phase 31 confirmed the admin children and the view-only fallback, plus `/analytics` and `/predictive`.
- Ready: yes.
- Message: `Place Analytics and Predictive Intelligence under Finance`

### Group D — Restored finance regression test

- Path: `tests/test_finance_currency_rollup.py`
- Summary: Puts back the unconverted-quote FY and cockpit test removed in `5fe739c`.
- Depends on: finance code already in HEAD (`562a8bf` and later). It does not depend on Group E.
- Risk: Low for product behavior. Medium for process, because Gate 2.20 recorded HEAD `5fe739c` and this HEAD is `42d2d6a`.
- Evidence: Gate 2.19 ran the test on a worktree of `5fe739c`. This gate did not rerun it.
- Ready: only after one fresh run on the current tree. Suggested message, unchanged from the earlier review: `Restore FY and cockpit unconverted quote regression test`

### Group E — Finance incomplete-rate labels

- Paths: `app/services/finance/dashboard_service.py`, `app/services/finance/receivables_service.py`, `frontend/src/components/finance/FinanceFyTurnoverSection.tsx`, `frontend/src/components/finance/FinanceOverviewPanel.tsx`, `frontend/src/components/finance/FinanceQuotesPanel.tsx`
- Summary: Surfaces `totals_status` / `incomplete_reason` and tells the user excluded quotes were not treated as zero.
- Depends on: none of the redesign groups. Keep it out of Group D so the test commit stays one file.
- Risk: Medium. The service keys are new response fields. This gate did not open the Finance screens for this copy.
- Evidence: none in Phase 31. That report says finance calculations were not changed and these files were left untouched by that phase. The diff shows they were already dirty before Phase 31.
- Ready: no. Needs a focused check that the new keys match what the panels read, then an owner decision.
- Message, if later approved: `Show when finance totals exclude quotes with no locked rate`

### Group F — Sales opportunity modules HEAD already imports

- Paths:
  - `app/models/sales_opportunity.py`
  - `app/db/phase121_sales_opportunity_schema_sync.py`
  - `app/services/sales_opportunity_service.py`
  - `app/api/v1/sales_opportunities.py`
  - `frontend/src/api/salesOpportunities.ts`
  - `tests/test_sales_opportunities.py`
  - `app/core/access_control.py`
  - `frontend/src/config/accessControl.ts`
  - `app/models/sales.py`
  - `app/services/master_data_delete_service.py`
  - `app/services/sales_work_queue_service.py`
  - `app/services/sales_work_service.py`
  - `frontend/src/api/salesWorkQueue.ts`
  - `frontend/src/components/customers/CustomerSalesSection.tsx`
  - `frontend/src/pages/admin/SalesWorkQueuePage.tsx`
- Summary: The pipeline service, schema sync, export permission, activity link, customer-delete blocker, and the account summary client. Without these files, startup and the committed account summary import fail.
- Depends on: all of the paths above together. Not on Groups A–C.
- Risk: High. Startup runs the phase121 sync. The activity table gains a foreign key. Customer delete gains a blocker. The PostgreSQL `ON DELETE` assessment was written and not applied. Phase 24 tests were reported earlier; they were not rerun for this inventory.
- Evidence: historical Phase 24 / 24.1 reports. Not re-established on `42d2d6a` in this gate.
- Ready: no, until `tests/test_sales_opportunities.py` is rerun on a temporary database and the owner accepts shipping the API while the pipeline screen stays off the Sales menu.
- Message, if later approved: `Add the sales opportunity service already imported at startup`

### Group G — Held

| Held set | Paths | Why |
| --- | --- | --- |
| HTTP 409 delete | `app/api/v1/router_factory.py` | Changes delete for every factory CRUD route. Earlier gates left it unstaged on purpose. |
| Allocation portfolio | `app/services/sales_allocation_service.py` | Drops inactive customers from portfolio. Separate product decision. |
| Unused pipeline screen | `frontend/src/pages/admin/SalesPipelinePage.tsx`, `frontend/src/components/sales/OpportunityLookupField.tsx` | Not mounted. The committed Sales menu does not expose them. |
| Pipeline subtitle | `frontend/src/components/sales/SalesWorkspaceHeader.tsx` | One line that advertises a pipeline the current menu does not show. |
| Generated / local | `router_factory.cpython-313.pyc`, `sync.ffs_db`, `data/health_history.json`, `docs/IT_IMPORT_RESULT.md` | Not source. |

### Group H — Documentation, only if the owner wants the record

Do not mix these into application commits.

Current QA record: `docs/PROTRACK_PHASE_31_VISUAL_QA_COMPLETION_REPORT.md`.

Redesign notes that still say PARTIAL: the four `docs/PROTRACK_*REDESIGN*` and finance navigation reports.

Historical notes tied to older commits: Gate 2.17 through 2.20, Phase 24, Phase 24.1, and the FK assessment. Gate 2.20’s “ready to commit” line names HEAD `5fe739c`. That is not this HEAD.

This Gate 32 report stays untracked until a later decision.

## 6. Mixed-change files

No tracked file mixes two unrelated features in a way that requires a hunk split before a decision.

- `PlanningBoardPage.tsx` contains the light theme, the card layout, and the active-team filter. They are one screen. Committing the whole file in Group B is the separation strategy. Splitting it is not recommended.
- `permissions.ts` in this diff is only Finance children. Earlier sales-navigation work is already in HEAD.
- `router_factory.py` is only the 409 handler.
- `master_data_delete_service.py` is only the opportunity blocker.

The worktree as a whole is mixed. That is why the groups exist.

## 7. Dependencies and proposed commit order

1. **Group A** — tokens. Shared foundation.
2. **Group B** — Projects board and wall layout.
3. **Group C** — Finance navigation. Independent of B; order after A is for review, not for compilation.
4. **Group D** — finance test, one file, after a fresh run on this HEAD.
5. **Group E** — finance labels, only after a focused check. Not part of D.
6. **Group F** — opportunity modules. Do this before any clean checkout is expected to boot. It does not belong inside A–C.
7. **Group G** — do not include until a separate decision.
8. **Group H** — documentation last, and not inside the code commits.

Groups A–C can be reviewed as the redesign. Groups D–G are older uncommitted work that happened to still be in the tree. Phase 31 did not create them.

## 8. Risk and issue register

| Issue | Level | Fact |
| --- | --- | --- |
| HEAD imports opportunity modules that are untracked | High | `api.py` and `main.py` in `42d2d6a` import them. A clone of HEAD without the working tree fails those imports. |
| Phase121 sync is not an Alembic migration | High | Startup creates or alters opportunity tables. The FK assessment says a PostgreSQL `ON DELETE SET NULL` was not applied. |
| Customer delete blocker | Medium | Deletes gain an opportunity count. No schema drop. Historical customers are not deleted by this diff. |
| Activity `opportunity_id` FK | Medium | New nullable column. Existing activity rows stay valid if the column is added as nullable. |
| HTTP 409 on all factory deletes | Medium | Behavior change beyond the redesign. Hold. |
| Inactive customers omitted from allocation portfolio | Medium | Data remains. The portfolio query changes. Hold. |
| Finance label response keys | Medium | Additive JSON. Not rechecked in this gate. |
| Theme tokens | Low | Global color change. Sidebar navy kept. |
| Projects team filter | Low | UI only. Wall API still returns empty teams. Phase 31 confirmed hide and reappear. |
| Wall monitor | Low | Separate layout kept. Phase 31 signed in as that role. |
| Gate 2.20 “ready” text | Process | Written when HEAD was `5fe739c`. Do not treat it as approval for `42d2d6a` without a new test run. |
| Redesign reports say PARTIAL and Phase 31 says PASS | Process | Different checklists. Phase 31 is the later visual QA. It does not erase the open directory items (no drag reorder, owner is a user id, customer-since range is API-only). |
| `PlanningBoardPage` actual hours | Low, pre-existing | Phase 31 saw a team-only PATCH replace seeded actual hours via `recalculate_project`. Not introduced as a new edit in that phase, and not fixed. |
| Secrets | None seen in the diffs. `.env.development` is ignored and was not read. | |
| `PROTRACK_PHASE4` | Not in the diff. | |

No duplicate implementation of the planning board was found. `/planning-board` remains the wall route. `/projects` embeds the same page for normal users.

## 9. Validation evidence and outstanding checks

### Reported earlier, not re-run here

Phase 31, on this dirty tree and a temporary SQLite file, reported:

- `npx tsc -b --pretty false` exit 0
- `npm run build` exit 0
- `pytest tests/test_planning_board.py tests/test_sales_customer_directory.py`: 19 passed
- Browser review of populated cards, team hide/reappear, wall-monitor role, customer directory edits, and Finance routes

That run included the opportunity modules, the 409 handler, and the finance label files. It does not prove each future commit is green by itself.

Gate 2.19 ran the restored finance test against `5fe739c`, not against `42d2d6a`.

Phase 24 / 24.1 reports say the opportunity tests passed on earlier temporary databases. This inventory did not open those databases.

### Established by this read-only inspection

- Branch, HEAD, empty index, and the file lists above.
- The opportunity import gap in HEAD.
- Pipeline page is unreferenced by the committed router.
- Which diffs are redesign, finance labels, opportunity, 409, portfolio, or generated.

### Still outstanding

- Rerun the finance currency file on a temporary database at this HEAD before Group D.
- Rerun `tests/test_sales_opportunities.py` on a temporary database before Group F.
- Read the Finance screens after Group E. Do not treat Phase 31 as that check.
- Decide Groups G and H. This gate does not approve them.
- Do not call the working tree production-ready. It is uncommitted, the branch is 21 commits ahead of origin, and the opportunity schema path is startup sync rather than a reviewed Alembic revision.

This gate did not rerun tests, because a run would write caches and database files. No production database was opened.

## 10. Files recommended for exclusion

- `app/api/v1/__pycache__/router_factory.cpython-313.pyc`
- `sync.ffs_db`
- `data/health_history.json`
- `docs/IT_IMPORT_RESULT.md`
- `.env.development` and other ignored caches, backups, and bytecode
- `frontend/src/pages/admin/SalesPipelinePage.tsx` and `frontend/src/components/sales/OpportunityLookupField.tsx`, until a route decision
- `frontend/src/components/sales/SalesWorkspaceHeader.tsx`, until the pipeline sentence is wanted
- `app/api/v1/router_factory.py` and `app/services/sales_allocation_service.py`, until a separate decision
- Gate 2.17–2.20 and Phase 24 reports, unless the owner explicitly wants historical notes committed with a message that says they describe older commits

## 11. Proposed commit messages

| Order | Group | Message | Commit now? |
| --- | --- | --- | --- |
| 1 | A | Use the pearl palette on shared surfaces | After owner authorization |
| 2 | B | Show the planning board inside the application shell | After owner authorization |
| 3 | C | Place Analytics and Predictive Intelligence under Finance | After owner authorization |
| 4 | D | Restore FY and cockpit unconverted quote regression test | After a fresh test run and a one-file authorization |
| 5 | E | Show when finance totals exclude quotes with no locked rate | Not yet |
| 6 | F | Add the sales opportunity service already imported at startup | Not yet |
| — | G | No message. Hold. | No |
| — | H | Record the redesign QA notes | Only if documentation commits are requested |

## 12. Final recommendation

**PARTIAL**

The inventory is complete enough to plan commits. Groups A, B, and C match the redesign and have Phase 31 evidence on this worktree. They are the only groups that are close to a future authorization.

Group D should stay a single authorized file, and it needs a test run at `42d2d6a` because the last written approval names an older HEAD.

Group F should not be left untracked forever, because HEAD already imports it, but it is not ready to commit until its tests are rerun.

Groups E and G need an explicit decision. Generated files stay out.

Nothing in this gate was staged or committed.
