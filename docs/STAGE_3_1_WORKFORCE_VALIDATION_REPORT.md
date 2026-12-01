# Stage 3.1 workforce validation report

Date: 1 December 2026. Validation only. No application source was edited. Production was not opened.

Status: **PARTIAL**

The Workforce consolidation is consistent with the Stage 3 scope and is usable in the developer environment. Two Playwright cases failed on ambiguous locators, and a restricted-role sign-in was not available. No application defect was changed or approved for a fix.

## Scope

Reviewed:

- `docs/STAGE_3_PRE_IMPLEMENTATION_AUDIT.md`
- `docs/STAGE_3_WORKFORCE_CONSOLIDATION_IMPLEMENTATION_REPORT.md`
- `frontend/src/utils/permissions.ts` Workforce nav and view list
- Routes `/workforce`, `/workload`, `/resource-planning`, `/calendar`
- `RoleRoute` and `ModuleRoute`
- `frontend/e2e/resource-planning.spec.ts` and `frontend/playwright.config.ts`

The implementation still reuses the three existing pages. It does not change workload, allocation, calendar, assignment, or permission rules. `/workforce` redirects to the first allowed view, with Workload first when that module is granted.

## Environment

- Branch `rca/shared-regression-recovery`. Local Vite `http://127.0.0.1:5173` and API `http://127.0.0.1:8000`.
- Developer database `protrack.db`. Read-only role lookup. No rows were edited.
- Browser session: existing developer admin.
- Playwright was run with `E2E_SKIP_ADMIN_ENSURE=1`. The published global setup rewrites the admin user record. That step was skipped so this validation would not reset the developer admin.

## Playwright

Command: `npx playwright test e2e/resource-planning.spec.ts --reporter=list` from `frontend`.

Chromium was installed first because the browser binary was missing. Result: **2 passed, 2 failed** (11.6s, plus the setup login).

| Test | Result |
| --- | --- |
| authenticate as admin | Passed |
| loads hierarchy tabs: Forecast and Reports | Passed. Heading “Workforce” and “Resource Planning view” were found. Forecast and Reports content was visible. |
| shifts calendar exposes Day / Week / Month modes | Failed before the Day/Week/Month checks. `getByText('Unassigned')` matched two visible nodes: “Unassigned shift” and a button whose name includes “Unassigned”. Playwright strict mode rejected the locator. |
| selecting a designer shows the IT resource profile | Failed. The `.or()` locator matched both the “Assign resources” button and the text “No shift, hardware, software, or IP assigned yet.” Strict mode rejected that because both were visible. The click that would open the assign dialog did not run. |

Classification: test defect. The page content the assertions look for is present more than once. This is not a missing Workforce control. The assertions were not edited.

`/settings/public` logged an existing HTTP 500 during Playwright startup. That call is outside Workforce.

## Permission validation

**PARTIAL.** No usable restricted login.

Active roles in `protrack.db`: Admin 1, Engineering Manager 2, Designer 2, Junior Designer 2, Senior Designer 4, Surfacer 1. There is no Design Leader user.

`anurag@prosohm.com` is an Engineering Manager whose stored module list includes workload and resource planning and does not include calendar. `ranjith@prosohm.com` is a Surfacer with default modules. The developer test password was rejected for both (HTTP 401). No other password was tried. No user, permission, or role was created or edited.

Code review, not a signed-in check:

- The switcher is built from `canViewWorkload`, `canViewResourcePlanning`, and the calendar module. A missing view is omitted.
- `/workload` and `/resource-planning` still use `RoleRoute` and redirect to `/dashboard` when denied.
- `/calendar` still uses `ModuleRoute` and redirects when the calendar module is absent.
- `test_default_modules_calendar_for_leaders_only` still says Design Leader and Engineering Manager include calendar, and Designer roles do not. That test passed. It uses role defaults, not the live `anurag` override.

## Visual validation

Developer admin, Cursor browser:

| Viewport | Switcher right edge | Page scroll width | Overflow |
| --- | --- | --- | --- |
| 1280×800 | Calendar view at 1241 | 1265 | No |
| 1440×900 | Calendar view at 1401 | 1425 | No |

At 1280 the switcher selected Resource Planning (`/resource-planning`) and Calendar (`/calendar`). At 1440 it selected Workload and returned to `/workload`. All three buttons were inside the viewport. Sidebar Engineering Operations was Dashboard, Projects, Timesheets, Workforce, Assistant.

## Regression

- `npx tsc -b` in `frontend`: exit 0.
- `test_default_modules_calendar_for_leaders_only`, `test_project_timeline_respects_team_confidentiality`, `test_engineering_calendar_endpoint`, and `tests/test_resource_planning.py`: **8 passed** (18.59s).
- No migration or schema file was added.
- No project or assignment write was performed. The Playwright profile test stopped before the assign click.

## Defects

1. Playwright strict-mode failures in the shift-hierarchy and IT-profile cases, described above. Not fixed in this stage.
2. Restricted-role browser check could not be completed because the two candidate accounts returned 401.

No Workforce layout or route defect was found in the admin session.

## Code and data

No application, test, permission, database, or schema change was made by this validation. Playwright wrote local failure artifacts under `frontend/test-results`.

## Production

Not accessed.

## Final assessment

Stage 3 is accepted in the developer environment for the admin Workforce workspace: one nav entry, three existing views, legacy routes, and both desktop widths.

The validation status stays **PARTIAL** because the Playwright file did not fully pass and a restricted-role session could not be opened. Neither gap showed a Workforce product defect that needs a code change before Stage 4, and Stage 4 was not started.
