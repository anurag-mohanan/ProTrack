# Stage 6 pre-implementation UI audit

Date: 1 December 2026. Branch `rca/shared-regression-recovery`. Working tree already contains uncommitted Stages 1–5. This audit did not change application code. Production was not opened.

## Shared structure

ProTrack already has one design system. It is not missing a component library.

- Tokens: `frontend/src/theme/designTokens.ts`, `prosohmColors.ts`.
- Theme: `prosohmTheme.ts` and `createAppTheme.ts` set button radius, button padding, card radius, card shadow, and type scale from branding preferences.
- Page shells: `PageContainer`, `PageHeader`, `ModernPageHeader`. The top bar title comes from breadcrumbs. `PageHeader` intentionally does not repeat that title.
- Tables: `OperationalDataTable` and `ProsohmDataGrid`, with density `small` and shared container styles in `componentStyles.ts`.
- Filters: `FilterToolbar`, `FilterDrawer`, `FilterGroup`, `SearchToolbar`, `FormSelect`.
- Actions: `ProsohmButton` plus the theme `MuiButton` overrides.
- Forms: `FormField`, `FormSection`, `FormDrawer`.
- Dialogs: `DeleteDialog`, `DeleteRecordDialog`, and ordinary MUI dialogs inside pages.
- Status: `StatusBadge` and `HealthIndicator` map existing status values to token colors. They do not define the statuses.
- Cards: `KpiMetricCard`, `DashboardPanel`, `AppCard`, `StatisticCard`.
- Workspace switchers: `WorkforceViewSwitch` is used by Workforce, HR, and Sales. Projects and Analytics repeat the same toggle styles in their own files.

## Inconsistencies that are safe to close

- `ModernPageHeader` leaves `mb: 3` under the title. The newer workspace headers use about half of that.
- `PageHeader` uses a larger action gap than those workspace headers.
- Projects and Analytics copy the toggle-button styles instead of using `WorkforceViewSwitch`. The Projects copy also has a dark tone for the planning board. That tone has to stay.

## What should stay module-specific

- Table columns, sort, filters, pagination, and exports.
- Form fields, required rules, and validation text.
- Dialog workflows and confirmation copy.
- Status values, health calculations, and badge meanings.
- Dashboard numbers.
- Sidebar structure for Projects, Workforce, Analytics, HR, Sales, Finance, IT, and Admin.
- Page-specific layouts such as the planning-board TV chrome, the calendar Gantt, and the admin manage directory.

## Strategy

Change only the shared header spacing and the shared view switcher. Do not restyle every table, form, dialog, or card in this pass. Those already flow through the design system, and a blind restyle would touch every module without a page-by-page check.

Sequence for this pass:

1. Tighten `ModernPageHeader` and `PageHeader` spacing.
2. Teach `WorkforceViewSwitch` the existing light and dark tones, including wrap.
3. Point the Projects and Analytics switchers at that component.
4. Leave tables, filters, buttons, forms, dialogs, status colors, and cards on their current shared implementations.

## Risks

- A shorter header changes every page that uses `ModernPageHeader`. Content and actions stay. Only the gap under the header changes.
- The planning-board switcher must keep its dark colors.
- Wrapping the toggle row can move it under the title on a narrow header. That is the existing Sales behaviour at 1280 and is preferable to clipping.

## Sequence after this pass

Further table, form, and dialog density changes should be a separate approved pass with a consumer list. They are not required to make the shared patterns consistent.
