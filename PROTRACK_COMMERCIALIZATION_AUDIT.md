# ProTrack commercialization audit (Phase 0)

Read-only inspection of the repository as it exists. No application code, configuration, schema, or database was changed for this audit. Findings are what the code does today. Recommendations are marked as such and are not implemented.

Inspection date: 26 November 2026. Stack confirmed from `requirements.txt` and `frontend/package.json`: FastAPI, SQLAlchemy 2, Alembic (one revision), SQLite by default with a PostgreSQL driver present, React 19, TypeScript, Vite, MUI, TanStack Query, React Router.

---

## A. Executive summary

**Maturity.** ProTrack is a broad, single-company engineering-operations product. It already covers projects, milestones, templates, timesheets, customers, finance (quotes, invoices-as-lines, payments, expenses, planning), HR, IT assets, help desk, reports, an AI assistant, predictions, and a management cockpit. A commercial tenancy spine exists (`tenants`, `feature_flags`, `tenant_id` on most business tables, ORM select filters, optional Postgres row-level security). That spine is not yet a multi-company SaaS.

**Strengths.**

- Domain coverage is deep for a tool-design / engineering-services company: delivery, time, commercial quotes, and IT provisioning are implemented, not mocked.
- Permissions are action-based (view, create, edit, delete, approve, export, import, configure) plus special permissions, not only role names (`app/api/auth_deps.py`).
- Most business tables carry `tenant_id` through `TenantMixin`, with tenant-scoped unique constraints (phase 71).
- Company name, currency, timezone, and financial-year start month are stored on `company_settings` and can differ from the defaults.
- Backend tests are numerous (on the order of 120 pytest modules under `tests/`). Isolation of ORM lists across two tenants is tested (`tests/test_cross_tenant_isolation_probe.py`).

**Major risks.**

1. The request tenant is an optional `X-Tenant-Id` header that defaults to a hardcoded Prosohm UUID. It is not checked against the signed-in user. Safety today depends on the user lookup itself being tenant-filtered, which turns a mismatched header into HTTP 401 rather than an explicit membership check (`app/core/request_logging.py` lines 49–59).
2. Users have one `tenant_id`. There is no membership table. A person cannot belong to two companies.
3. Unbound work (startup, the job runner, tests) silently uses the Prosohm tenant (`app/db/tenant_filter.py` lines 28–30).
4. Relationship loads skip the tenant filter (`app/db/tenant_filter.py` lines 56–57). Raw SQL does not pass through it. Postgres RLS is off unless `PROTRACK_ENABLE_PG_RLS` is set, and the default database is a single SQLite file.
5. Schema change is a long chain of startup “phase sync” scripts, not a reviewable Alembic history. The only Alembic revision’s downgrade drops every table (`alembic/versions/001_r1_baseline.py`).
6. Finance, branding, seeds, enums, and copy still assume Prosohm, India, INR, April–March, and GST. Reporting currency logic is INR-specific even though a company currency field exists.
7. There is no subscription, billing, or tenant onboarding product. Editions and feature flags exist as data, not as an enforced commercial lifecycle.
8. Production can boot with the development JWT secret. Strict refusal is opt-in (`PROTRACK_STRICT_SECURITY` defaults false). `INTERNAL_RELEASE` defaults true and skips forced password change.

**Overall.** Suitable as the internal system of record for one engineering company, with a tenancy retrofit started but not safe to sell as isolated multi-company SaaS. Commercialization should harden the tenant boundary and the schema process before generalizing modules.

---

## B. Existing architecture

### Backend

Entry point: `app/main.py`. FastAPI app, lifespan runs security warnings, optional runtime dependency install, `Base.metadata.create_all`, then a long ordered list of `ensure_phase*` functions (phase 7 through phase 114 are imported; the startup list begins at the later phases and continues through earlier ones). Description string is “Engineering management platform API for Prosohm Projects Pvt. Ltd.” (`app/main.py` around the `FastAPI(...)` constructor).

API prefix is `/api/v1` via the router in `app/api/v1/api.py`. There is no `/api/v2`. Routers are included explicitly (auth, lookups, users, teams, projects, milestones, timesheets, finance, HR, IT, commercial, tickets, reports, assistant, predictions, management, and others). Several master-data resources are built by `build_crud_router` in `app/api/v1/router_factory.py`.

Database: `app/db/session.py`. `DATABASE_URL` defaults to `sqlite:///./protrack.db`. Non-SQLite engines set `pool_pre_ping`. Sessions register the tenant filter and optional Postgres RLS hooks at import time.

Models live under `app/models/` (`models.py`, `finance.py`, `it_operations.py`, `foundation.py`, `sales.py`, `management.py`, and smaller modules). Mixins: `TimestampMixin`, `TenantMixin` (`app/models/mixins.py`). Enums are mostly Python `enum.Enum` stored with `native_enum=False` (`app/models/enums.py`), so the database stores strings, not Postgres enum types. Adding a value is a code change, not a migration of a native enum, but the allowed set is still not admin-editable.

Migrations: Alembic is a dependency and `alembic/versions/001_r1_baseline.py` calls `Base.metadata.create_all` on upgrade and `drop_all` on downgrade. The revision comment says existing deployments should keep using phase sync, and a greenfield Postgres install should run Alembic once and then start the API so phase sync fills columns. Phase sync is the real schema history (more than 90 `ensure_*` functions under `app/db/`).

Authentication: OAuth2 password bearer, JWT HS256 (`app/core/auth.py`, `app/api/auth_deps.py`). Token carries user id, email, name, role, permission names, team ids, token version, optional impersonator. It does **not** carry `tenant_id`. Access token lifetime defaults to 480 minutes. Lockout, password history, and idle timeout exist, with idle timeout defaulting to off. OIDC login routes exist (`app/api/v1/auth.py`, `/oidc/login` and callback) and are gated by environment plus a feature flag.

Authorization: `require_roles`, `require_module_action`, `require_special`. Role defaults and special permissions are in `app/core/access_control.py` and `app/core/permissions.py`. These are global role definitions, not per-tenant policy packs, even though `roles` rows are tenant-scoped in the database.

Validation: Pydantic v2 request bodies, plus `ProTrackValidationError` in services. Business rules often live in `app/services/`, but large route modules (`app/api/v1/finance.py`, `app/api/v1/projects.py`) still orchestrate writes.

Logging: `protrack.startup`, `protrack.api` request middleware (`app/core/request_logging.py`). No error-monitoring vendor is wired in the dependencies.

Background work: `background_jobs` table and `python -m app.jobs.runner` (`app/jobs/runner.py`). The runner does not set a tenant. With no request context, the ORM filter resolves to the Prosohm tenant id.

Files: `PROTRACK_UPLOAD_DIR` defaults to `<repo>/uploads` (`app/core/config.py`). Company logos go to `uploads/company`. Paths are not tenant-prefixed in configuration. Import roots are filesystem sandboxes.

Startup side effect: `PROTRACK_AUTO_INSTALL_DEPS` defaults on and can install packages into the running environment (`app/main.py` lifespan). That is an operational risk for a hosted product.

### Frontend

`frontend/` is a Vite + React 19 + MUI application. Routing is declared in `frontend/src/App.tsx` (login, dashboard, projects, timesheets, approvals, reports, finance, HR, IT, admin settings, management, predictive, assistant, help desk, resource planning). Navigation for admin is `frontend/src/config/adminNavigation.ts`. There is no Redux. Server state is TanStack Query. Auth token is stored in `localStorage` (`frontend/src/services/authStorage.ts`) and attached by Axios (`frontend/src/api/client.ts`). The frontend does not send `X-Tenant-Id`.

UI is organized by area (`components/projects`, `components/finance`, `components/it`, `components/hr`, `components/management`, and so on) with shared pieces (`components/common`, `components/ui`, `components/layout`). `ProsohmButton` is a shared control whose name is the company, not the behavior. Forms are mostly local React state plus MUI, not a shared schema library. Tables use MUI Data Grid in places and custom tables in others. Permissions on the client mirror the backend catalogs in `frontend/src/config/accessControl.ts` and `frontend/src/utils/permissions.ts`. Client checks hide UI; they are not the security boundary.

### What is not a separate module

There is no `tasks` table and no QA product module. Work is modeled as project milestones, task types (a lookup), and timesheet entries. Quality tracking, where present, is inside project workflow, tickets, or reports, not a standalone QA system.

---

## C. Module inventory

For each area: what exists, where it lives, data, coupling, hardcoding, and what commercial generalization would require. “Generalize” is a recommendation, not a design commitment.

### Projects, milestones, templates, task types

Function: project register, workspace, stages, estimates, baselines, hold, classification, templates and template reconciliation, milestones, task-type lookup, workstreams.

Backend: `app/api/v1/projects.py`, `milestones.py`, `project_templates.py`, `project_types.py`, `project_planning.py`, services under `app/services/` (`project_hold_service.py`, `milestone_workspace_service.py`, `project_estimate_service.py`, and others).

Frontend: `/projects`, `/projects/:id`, archived projects, template dialogs, workspace panels.

Data: `projects`, `milestones`, `project_types`, `project_templates`, `project_template_milestones`, `project_stage_estimates`, `project_estimate_revisions`, `project_baseline_revisions`, `project_stage_history`, `task_types`, `project_small_task_types`, `workstreams`, `project_workstreams`.

Dependencies: customers, teams, streams, users, timesheets, quotes (commercial link), documents.

Hardcoding: `ExecutionStatus` and `ProjectStage` and `ProjectHealth` are code enums (`app/models/enums.py`). Stage labels include engineering terms such as “Blockout”, “Intermediate Design”, “Final Design”. Project types and templates are data.

Limits: statuses and stage model are not tenant-configurable without a code release. Milestone names on a template are data, but the stage machine is not.

Commercial requirement: keep templates as data; make stage sets and health rules configurable per tenant, or accept a fixed engineering methodology as the product.

### Timesheets and approvals

Function: monthly timesheets, entries, non-productive codes, approvals inbox, imports, utilization, customer timesheet pack.

Backend: timesheet routers, `app/services/timesheet_workflow_service.py`, `app/services/actual_hours.py`, `app/services/reporting/customer_timesheet_pack.py`.

Frontend: `/timesheets`, `/approvals`, report panel `CustomerTimesheetPackPanel.tsx`.

Data: `timesheets`, `timesheet_entries`, `timesheet_entry_deletion_logs`, `timesheet_import_history`, `non_productive_codes`.

Hardcoding: editable-month window defaults in config (`PROTRACK_TIMESHEET_EDITABLE_MONTHS_BACK`). The customer pack docstring and UI say “Prosohm-style”; the company name on the export falls back to the string `"Prosohm"` (`customer_timesheet_pack.py`).

Commercial requirement: approval chains and the export layout should read company settings only, with no company-name fallback.

### Teams, departments, resource allocation

Function: teams, membership periods, org departments, streams, skills, planning board, workload, shifts (`rp_shifts`).

Data: `teams`, `team_members`, `team_membership_periods`, `org_departments`, `departments`, `streams`, `working_models`, `rp_shifts`, `rp_shift_assignments`.

Hardcoding: startup seeds engineering streams and named finance teams (corporate shared services, overhead merges in phase 23 / 33 / 35). Those seeds are Prosohm org structure if they insert fixed names on every boot.

Commercial requirement: seeds must run only for the original tenant or be replaced by an onboarding template the tenant chooses. Do not insert “BIW” or “Corporate Shared Services” into every new company.

### Customers and contacts

Function: customer master, contacts, payment-term defaults, sales profile (account type, relationship, priority, owner) on `customer_sales_profiles`.

Backend: CRUD router plus `app/api/v1/sales_profile.py`.

Frontend: `/admin/customers`, `/customers`, `CustomerSalesSection.tsx`.

Data: `customers`, `contacts`, `contact_types`, `customer_payment_milestones`, sales lookup tables.

Hardcoding: customer currency exists (phase 26). Sales lookups are tenant-scoped data. No separate CRM product.

Commercial requirement: already close to configurable. Remove any customer-name branches if found in imports; none were required for the sales profile itself.

### Finance

Function: quotes and revisions, invoice lines, payment lines, receivables, expenses, cost centres, budgets, annual plan, loans, overdraft, investments, FX, dashboard, ERP CSV export. Invoice is not a separate document header; it is `quote_invoice_lines` on a quote.

Backend: `app/api/v1/finance.py` and `app/services/finance/*`.

Frontend: `/finance` and `frontend/src/components/finance/`.

Data: see `app/models/finance.py` (`quotes` through `finance_cash_positions`, plus `currencies` and `fx_rates`).

Hardcoding and limits:

- `CompanyFinanceSettings.base_currency` defaults to INR. Reporting math in `fx_service.py` treats INR as the only reporting currency (`BASE_CURRENCY = "INR"`, `locked_inr_per_unit`).
- `company_settings.currency` defaults to INR, timezone `Asia/Kolkata`, FY start month 4 (`app/models/foundation.py` lines 38–48). FY resolution reads the settings row (`fy_calendar_service.py`).
- `corporate_tax_percent` defaults to 30, commented as India corporate tax (`finance.py` around the finance settings model).
- `ExpensePaidBy.prosohm` is an enum value meaning “paid by the company” (`enums.py`). Dashboard and P&L branch on that value (`dashboard_service.py`, `monthly_pnl_service.py`).
- `currencies` has no `tenant_id`. `is_base` is a global flag.
- GST number is a column on company settings.

Commercial requirement: one reporting-currency implementation driven by `company_finance_settings.base_currency`, a payer enum that is not named Prosohm, and per-tenant currencies. Do not keep a second INR-only total path.

### IT assets, inventory, licenses

Function: assets, computers, networks, software catalog and license pools, provisioning, workstation packages, virtual seats, stock, suppliers, imports.

Backend: `it_operations`, `it_inventory`, `it_allocation`, `it_provisioning`, `workstation_packages` routers. Models in `app/models/it_operations.py` (largest model file).

Frontend: `/it/*` routes in `App.tsx`.

Commercial requirement: the module is tenant-scoped if `TenantMixin` is applied on those models (the IT models follow the same pattern as the rest of the ORM). Numbering and workflows are product features. License is seat/pool tracking, not ProTrack product licensing.

### HR, performance, onboarding, exit

Function: users as employees, onboarding checklists, training courses, exit interviews, past employees, compensation change requests, performance review templates, cycles, sheets, sections, items.

Frontend: `/hr/*`, `/performance/*`.

Hardcoding: Indian-company assumptions show up as GST, FY, and timezone defaults more than as HR statute tables. Review templates are data.

Commercial requirement: employee lifecycle can stay; statutory fields (tax ids, leave law) need to be configuration, not implied.

### Help desk

Function: tickets, comments, routing rules, SLA policies, assignment history. Frontend `/help-desk`. This is the closest thing to a quality/issue queue. It is not a full QA module (no test-case or NCR entity was found in the model list).

### Dashboards, reports, management, predictions

Function: operational dashboard, report exports, control tower risk findings, forecasting, prediction runs, management cockpit (objectives, initiatives, reviews, actions), AI assistant with tools.

Data: `project_risk_*`, `predictions`, `strategic_objectives`, `ai_conversations`, and related tables.

Hardcoding: assistant tests and prompts refer to Prosohm and “FY”. Tool implementations call the same finance services, so they inherit INR and tenant-filter behavior.

Commercial requirement: prompts and export letterheads must use the tenant pack. Cross-tenant tool calls must be impossible even if the model asks.

### Notifications, email, documents, settings, admin

Function: in-app notifications, SMTP settings (password encrypted with `PROTRACK_ENCRYPTION_KEY`), email templates and queue, holidays, branding, file path settings, audit activities, backup settings page, commercial readiness sign-off screens.

Data: `notifications`, `email_settings`, `email_templates`, `email_messages`, `activities`, `company_settings`, `branding_settings`, `document_assets`.

Commercial requirement: SMTP and file storage must be per tenant and must not share one disk prefix.

### Commercial spine (already in the product)

`/api/v1/commercial` (`app/api/v1/commercial.py`): current tenant, terminology pack, numbering pack, tenant list and create, feature flags. Editions in `app/core/editions.py`: trial, starter, professional, business, enterprise, with default flags for modules. Flags are stored per tenant. This audit did not find a billing provider, subscription state machine, or seat counter.

---

## D. Database architecture

### Shape

One relational schema. `tenants` is the company row (no `tenant_id` on itself). `feature_flags` points at a tenant with `ON DELETE CASCADE`. Almost every other business table uses `TenantMixin`: `tenant_id` UUID, FK to `tenants.id` `ON DELETE RESTRICT`, indexed, Python default = request tenant or Prosohm, server default = the Prosohm UUID literal (`app/models/mixins.py` lines 7–46).

Unique constraints were rebuilt to include `tenant_id` (phase 71), for example `uq_users_tenant_email`, `uq_customers_tenant_code`, `uq_company_settings_tenant`.

`currencies` is global (primary key is the currency code, no tenant). FX rates are tenant-scoped.

Relationships are ordinary SQLAlchemy FKs (project to customer, quote to project, invoice line to quote, timesheet entry to project and user, asset assignment to user, and so on). Cascades are mixed: tenant delete is restricted for business rows, so a tenant cannot be removed while data remains; feature flags cascade.

Enums are application-level. Nullable columns are widespread on dates, optional FKs, and notes. A full column-level nullability catalog is the model source; this audit did not dump the live SQLite file, so physical indexes that phase sync added outside the models may exist only in a migrated database.

### Logical domains

| Domain | Representative tables |
| --- | --- |
| Tenancy | `tenants`, `feature_flags` |
| Identity | `users`, `roles`, `password_history`, `login_sessions`, `security_policy_settings` |
| Org | `teams`, `team_members`, `org_departments`, `streams`, `working_models` |
| Customers | `customers`, `contacts`, `customer_sales_profiles` |
| Delivery | `projects`, `milestones`, `project_templates`, `timesheets`, `timesheet_entries` |
| Finance | `quotes`, `quote_revisions`, `quote_invoice_lines`, `quote_payment_lines`, `expenses`, `fx_rates`, plans, loans |
| IT | `assets`, `computers`, `software_license_pools`, provisioning and stock tables |
| People ops | onboarding, `exit_interviews`, `training_courses`, performance review tables, `tickets` |
| Platform | `background_jobs`, `email_messages`, `activities`, `api_keys`, `webhook_endpoints`, `company_settings` |

### Structural limits for a commercial product

- Retrofitting `tenant_id` onto a live SQLite file is already done for this deployment, but every raw SQL path and every relationship load is a hole.
- Global `currencies` plus INR-locked totals cannot represent two companies with different base currencies in one database without a model change.
- `CompanySettings` is one row per tenant, which is right, but defaults and seeds still create a Prosohm-shaped company.
- Startup DDL makes schema drift likely between SQLite (current operations) and Postgres (the intended server database). `001_r1_baseline` downgrade is destructive.
- There is no tenant-sharded database and no schema-per-tenant option. Isolation is row-level only.

**Recommendation (not implemented).** Stay on a shared schema with row-level tenant id, but make Postgres RLS mandatory in production, stop defaulting unbound sessions to Prosohm, and replace phase sync with forward-only Alembic revisions. Do not shard until a single enforced row-level boundary is proven.

---

## E. Prosohm-specific dependencies

Search covered application and frontend source for Prosohm, INR defaults, April FY, and named org seeds. Tests contain many `*@prosohm.com` fixtures; those are test data, not product logic.

| Occurrence | Class | Where | Notes |
| --- | --- | --- | --- |
| `PROSOHM_TENANT_ID` `00000000-0000-4000-8000-000000000001` and slug `prosohm` | Critical architectural dependency | `app/models/commercial.py` lines 21–23, `mixins.py` server default | Every legacy row and every unbound session belongs to this id. |
| `X-Tenant-Id` defaults to that id | Critical architectural dependency | `app/core/request_logging.py` lines 49–59 | Missing header means Prosohm. |
| API description “Prosohm Projects Pvt. Ltd.” | Branding | `app/main.py` FastAPI description | Public API docs. |
| Default URLs `protrack.prosohm.com`, `api.protrack.prosohm.com` | Configuration candidate | `app/core/config.py` lines 43–44 | Overridable by env. |
| `CompanySettings.company_name` default `"Prosohm"` | Data or seed configuration | `foundation.py` line 38 | Overwritten by settings if saved. |
| Timesheet pack fallback `"Prosohm"` and “Prosohm-style” label | Branding and business copy | `customer_timesheet_pack.py`, `CustomerTimesheetPackPanel.tsx` | Should use company settings only. |
| `ProsohmButton` component name | Harmless reference | `frontend/src/components/ui/ProsohmButton` and call sites | Rename is cosmetic. |
| `ExpensePaidBy.prosohm` | Business logic requiring generalization | `enums.py`; finance dashboard and monthly P&L | Means “paid by the operating company”. A second company cannot be named in this enum. |
| `BASE_CURRENCY = "INR"` and `locked_inr_*` | Business logic requiring generalization | `app/services/finance/fx_service.py` | Reporting path is INR even if settings say otherwise. |
| Currency INR, timezone Asia/Kolkata, FY month 4, tax 30, GST column | Configuration candidate and seed | `foundation.py`, `CompanyFinanceSettings` | Settings can override FY month and company currency; finance services still special-case INR. |
| Engineering stream and overhead-team seeds | Data or seed configuration | phase 23, 33, 35 and `engineering_stream_seed` | Risk of copying Prosohm’s org chart into new tenants if seeds are global. |
| Demo users and `@prosohm.com` | Data or seed configuration | tests and optional `PROTRACK_ENABLE_DEMO_SEED` | Must stay off in production. |
| Customer names in tests (for example “Prosohm Test Customer”) | Harmless reference | `tests/` | Not runtime logic. |

No evidence was found of a single customer’s commercial rules hardcoded as `if customer.name == "Alliance"`. Customer-specific behavior that exists is data (payment terms, currency, sales profile).

---

## F. Multi-tenant readiness

| Question | What the code does |
| --- | --- |
| Does a company entity exist? | Yes. `Tenant` (`tenants`). |
| Can a user belong to several companies? | No. `User` has one `tenant_id` from `TenantMixin`. No membership table. |
| Are records tied to a company? | Most business models include `tenant_id`. `currencies` does not. `tenants` does not point at a parent. |
| Database isolation? | Shared tables. ORM `SELECT` adds `tenant_id == effective tenant` (`tenant_filter.py`). Relationship loads are excluded. Postgres RLS exists but is disabled by default (`pg_rls.py`, `PROTRACK_ENABLE_PG_RLS`). SQLite cannot enforce RLS. |
| Do APIs enforce the boundary? | Indirectly. Middleware sets tenant from the header before auth. `get_current_user` loads the user with that filter, so a header for another tenant hides the user and returns 401. There is no explicit “this user is a member of this tenant” check, and the JWT has no tenant claim (`auth.py`). |
| Is tenant context available everywhere? | A context var. If unset, code uses Prosohm. The job runner never sets it. |
| Are permissions tenant-aware? | Role rows are tenant-scoped. The permission catalog and default role matrices in Python are global. |
| Background tasks? | They see only the default tenant unless a job sets context itself. A sweep can miss other tenants or, if it disables the filter, see all of them. |
| File storage? | One upload directory. Not separated by tenant in config. |
| Can reports cross companies? | ORM reports follow the filter. A report that uses `text()` SQL, `execution_options(skip_tenant_filter=True)`, or `without_tenant_filter()` can cross. Relationship graphs can also cross if a foreign key ever points at another tenant’s row. |
| Can the current relationships support isolation? | Yes, as a shared-schema model, if every read and write is covered and FKs cannot point across tenants. They do not support database-per-tenant without a new deployment design. |

**Retrofit risks.**

- Defaulting missing context to Prosohm hides bugs: a forgotten context looks like a successful Prosohm query.
- Header-selected tenant plus filtered user lookup is brittle. Any future `db.get(User)` that skips the filter becomes a cross-tenant login.
- Historical rows all carry the Prosohm id. A bad backfill assigns real customer data to the wrong company with no undo short of backup.
- SQLite production data must move to Postgres before RLS can be a control. That move is not a flag flip; phase sync and Alembic disagree.
- Global currency and INR reporting will mix or mislabel money if two tenants share the process.
- Admins can list tenants (`GET /commercial/tenants` is role Admin, not “admin of this tenant only” beyond the filter). Tenant rows themselves are not tenant-scoped, so a successful admin session can see other company names.

This is not ready for untrusted tenants in one database.

---

## G. Configurability assessment

| Item | Today | Should become admin config? | Should stay system logic? |
| --- | --- | --- | --- |
| Project types | Table `project_types` | Yes, already | — |
| Project statuses | `ExecutionStatus` enum | Yes, if customers need their own lifecycle | Transitions and invariants stay in code |
| Priority | Sales priorities are a lookup; project priority was not found as a free lookup | Yes where the field exists | — |
| Health | `ProjectHealth` green/yellow/red | Thresholds yes | The three-state idea can stay |
| Task types | `task_types` table | Yes, already | — |
| Milestone types / names | Template milestone rows | Yes, already | Scheduling math stays in code |
| Project templates | Tables plus reconciliation | Yes, already | Reconciliation rules stay in code |
| Approval workflows | Timesheet and ticket flows in services | Steps and roles yes | Engine stays in code |
| Departments, teams | Tables, plus name seeds | Yes | Seed lists must not be global |
| Roles and permissions | DB roles plus a Python catalog | Assignment yes | Dangerous actions stay code-enforced |
| Financial settings, currency, FY | `company_settings` and `company_finance_settings` | Yes | INR helpers must follow the setting |
| Custom fields | Not a generic custom-field framework | Later, per entity | — |
| Notifications | `notification_settings`, email templates | Yes, already partly | Delivery worker stays system |
| Reporting | Many fixed report implementations | Filters and branding yes | Each report’s definition stays code until a report builder exists |
| Terminology and numbering | Tenant JSON via `/commercial/me` | Yes, already started | — |
| Feature flags / edition | Catalog in `editions.py` | Which modules a tenant bought: yes | Flag key list stays product-owned |

---

## H. Security assessment

Findings, not a penetration test.

- **Secrets.** Default JWT secret is `dev-only-change-me-in-production`. Production logs the problem and still starts unless `PROTRACK_STRICT_SECURITY=true` (`config.py` lines 24–27 and 143–178). Encryption key for SMTP passwords is optional in development and derived from the JWT secret when unset (comment in `config.py`).
- **Token storage.** Browser keeps the access token in `localStorage`, which is readable by any script on the origin.
- **Session length.** Default access token is 8 hours. Idle timeout defaults to 0 (disabled). `INTERNAL_RELEASE` defaults true, which the config describes as skipping forced password change.
- **Tenant header.** See section F. Unauthenticated trust of `X-Tenant-Id` is limited by later auth, but it is the wrong control.
- **Impersonation.** JWT may carry `imp` (impersonator id). The audit did not re-verify every impersonation guard; the claim exists in `create_access_token`.
- **Rate limit.** SlowAPI is a dependency; auth endpoints default to 10/minute (`config.py`). Not a substitute for edge protection.
- **Request body cap.** 50 MB default, upload cap 25 MB.
- **CORS.** Local Vite origins plus the configured frontend URL.
- **Trusted hosts.** Middleware is added only when `PROTRACK_TRUSTED_HOSTS` is non-empty (`main.py`).
- **SQL.** Widespread `text()` in phase sync and some services. Phase sync runs as the application database user at startup, which is acceptable for a single operator and unsafe if that user is shared with tenants.
- **File paths.** Import and attachment roots are sandboxed by configuration. Uploads are not tenant-partitioned.
- **Dependencies.** Lifespan can auto-install packages. That should be off for any hosted build.
- **Audit.** `activities` records business actions. It is not a complete security event pipeline, and nothing in `requirements.txt` ships logs to an external monitor.
- **SSO.** OIDC routes exist and can be disabled. A testing authorize endpoint exists and is switched by `oidc_testing()` (`auth.py`). That endpoint must be impossible to enable in production.

---

## I. Technical debt

Ranked by how badly it blocks commercialization.

1. **Tenant context defaults to Prosohm and is not bound to the user** (`tenant_filter.py`, `request_logging.py`). Wrong-tenant bugs look like empty or Prosohm data.
2. **Phase-sync schema evolution** (90+ scripts, `create_all` on every boot, Alembic downgrade drops all tables). Unsafe for many customers and for Postgres cutover.
3. **INR reporting hardcoded beside a configurable base currency** (`fx_service.py` versus `CompanyFinanceSettings`). Two companies cannot report honestly in one codebase path.
4. **SQLite as the default and the operational database.** No RLS, file locking, weak backup story for SaaS.
5. **Relationship-load and raw-SQL gaps** in tenant filtering.
6. **God routers and services.** `finance.py` and `projects.py` API modules and `models.py` (users through tickets in one file) are hard to change safely.
7. **Duplicate department concepts.** `departments` and `org_departments` both exist (`foundation.py` and `models.py`).
8. **Expense payer enum named `prosohm`.**
9. **Startup seeds and demo flags** that know one company’s teams and domains.
10. **Background jobs without a tenant loop.**
11. **Frontend permission catalogs copied from the backend** (`accessControl.ts`). They drift.
12. **No first-class invoice or credit note.** Finance is quote-centric. Fine for Prosohm’s process, awkward as a generic finance product.
13. **Auto-install dependencies on startup.**
14. **Test suite size is a strength, but frontend unit tests are not in `package.json` scripts** (a few `*.test.ts` files import `vitest`, which is not a declared dependency). Playwright e2e exists (`frontend/e2e/`, `test:e2e`).

---

## J. SaaS readiness

| Area | Assessment |
| --- | --- |
| Authentication | Password JWT and optional OIDC are real. Not tenant-scoped tokens. Local storage. Long default lifetime. |
| Authorization | Strong for one company. Not a per-tenant policy product. |
| Data isolation | Partial. ORM select filter and unused-by-default RLS. |
| Database | Single schema, SQLite default, Postgres possible. |
| Scalability | One process, sync SQLAlchemy sessions, in-process assumptions. No horizontal tenancy story. |
| Performance | Some list-performance tests exist (`test_project_list_performance.py`). Not a capacity model. |
| Migrations | Not SaaS-safe. See debt item 2. |
| Backup | Admin UI route `/admin/settings/backup`. Implementation is an operator feature, not per-tenant point-in-time recovery. |
| Logging and monitoring | Stdout logs. No APM dependency. |
| Audit logging | `activities` and some security tables. Not immutable, not exported. |
| File storage | Local disk. |
| API | One internal `/api/v1`. Feature flag `feature.public_api` exists; a public API product was not verified as externally versioned. API keys and webhooks have tables (`integrations.py`). |
| Deployment | Env vars in `config.py`. No container or IaC was treated as the source of truth in this audit. |
| Environments | `PROTRACK_ENV` development vs production. Strict security is opt-in. |
| Secrets | Env vars. SMTP secret encrypted at rest if `PROTRACK_ENCRYPTION_KEY` is set. |
| Testing | Large pytest suite including tenant probe, commercial readiness, and RLS tests. Not a hosted CI description in this audit. Frontend automated coverage is thin. |
| Error monitoring | Not present as a product integration. |
| User onboarding | Employee onboarding module (HR). Not customer-company signup. |
| Subscription and licensing | Edition names and feature flags only. No invoices for ProTrack itself, no seats, no dunning. |

---

## K. Recommended target architecture

Not implemented. This is the smallest shape that matches the code already started.

1. **One shared Postgres database, row-level tenant id, RLS on in production.** Keep `tenants` as the company. Do not start with a database per customer.
2. **Tenant comes from the authenticated user, not from an unsigned header.** JWT includes `tenant_id`. Middleware sets context only after the user row matches that claim. Jobs set context explicitly per tenant and never default to Prosohm.
3. **Membership table only when a person must work in two companies.** Until then, one user row per company is acceptable if email uniqueness stays `(tenant_id, email)`.
4. **Company profile drives currency, FY, timezone, tax labels, and letterhead.** Finance totals call one conversion service whose reporting currency is the company setting. Retire `locked_inr_*` as the public API, or make it a wrapper around that setting.
5. **Rename company-payer from `prosohm` to a neutral value** with a migration that preserves existing rows.
6. **Feature flags stay the packaging mechanism.** Billing (whatever provider) only toggles flags and edition. Do not fork modules per edition.
7. **Schema changes are Alembic revisions only.** Phase sync freezes after a baseline taken from the current database. Downgrade of the baseline must not `drop_all`.
8. **Files in object storage keyed by tenant id.**
9. **Frontend reads terminology and branding from `/commercial/me/pack`**, which already exists, and stops embedding the company name in component names only as a later cleanup.

---

## L. Migration considerations

The running Prosohm application is the tenant `00000000-0000-4000-8000-000000000001`. Commercial work should keep that id stable so current rows remain valid.

Suggested order of operations, still without doing them:

1. Freeze product behavior. Take a backup of `protrack.db` before any later implementation (backups already exist under `Backups/`, which shows the operational habit).
2. Move that database to Postgres with a one-time copy, then turn on RLS for the Prosohm tenant only. Prove the existing pytest isolation tests against Postgres.
3. Stop new phase-sync scripts. Generate one Alembic revision that matches production, and leave `downgrade` empty or reversible.
4. Bind tenant context to the user while the only tenant is still Prosohm, so behavior does not change for current staff.
5. Only then create a second tenant in a staging database and attempt to use the product with no Prosohm seeds.
6. Change finance reporting currency only after the single conversion service matches today’s INR results for the Prosohm tenant (regression on existing quotes and expenses).
7. Do not rename `ExpensePaidBy.prosohm` in the same release as the database move.

Ongoing operations stay on the current build until step 4 is done. Staff should not be asked to learn a new data model for projects or timesheets.

---

## M. Prioritized roadmap

### P0 — Critical architectural prerequisites

| Item | Reason | Dependencies | Risk | Phase |
| --- | --- | --- | --- | --- |
| Bind tenant to the authenticated user; remove the Prosohm default for request handling | Cross-tenant header and silent default | None | High if rushed into production without tests; low if the only live tenant is Prosohm and tests cover 401 on mismatch | 0 implementation, first |
| Make unbound jobs fail or iterate tenants explicitly | Jobs currently see only Prosohm | Tenant binding | Medium: missed scheduled work during the change | 0 |
| Turn off startup package install in any shared environment | Untrusted or surprising code changes | Ops only | Low | 0 |
| Require real secrets when `PROTRACK_ENV=production` | Default JWT secret | Ops | Medium: will refuse to boot until secrets exist | 0 |
| Confirm OIDC test authorize cannot run in production | Auth bypass if mis-set | Config review | High if the flag is on | 0 |

### P1 — Core platform foundations

| Item | Reason | Dependencies | Risk | Phase |
| --- | --- | --- | --- | --- |
| Postgres cutover and mandatory RLS | SQLite cannot isolate tenants | P0 | High: data move | 1 |
| Alembic-only migrations; freeze phase sync | Cannot operate many customers on startup DDL | Postgres baseline | Medium | 1 |
| Per-tenant file key prefix | Shared disk leaks files | P0 | Low | 1 |
| Audit of `without_tenant_filter` and raw SQL call sites | Those are the remaining leak paths | P0 | Medium | 1 |
| Frontend token handling review (httpOnly cookie or equivalent) | localStorage XSS theft | Auth change | Medium for active sessions | 1 |

### P2 — Business module generalization

| Item | Reason | Dependencies | Risk | Phase |
| --- | --- | --- | --- | --- |
| Reporting currency follows company finance settings | INR helpers block other countries | P1 finance regression tests | High for money | 2 |
| Neutral company-payer value | `ExpensePaidBy.prosohm` | Data migration | Medium | 2 |
| Tenant-scoped seeds; no copied org chart | New companies would inherit Prosohm teams | P0 | Medium | 2 |
| Letterhead and exports use company settings only | “Prosohm” fallback on customer timesheets | Company profile | Low | 2 |
| Decide which enums stay fixed (project stages) | Engineering methodology vs generic PM | Product decision | Product risk, not data risk | 2 |

### P3 — SaaS commercialization

| Item | Reason | Dependencies | Risk | Phase |
| --- | --- | --- | --- | --- |
| Tenant signup and first-admin invite | No company onboarding | P1 | Medium | 3 |
| Enforce feature flags on routers, not only store them | Editions do not gate the API today (catalog exists; full enforcement was not verified on every router) | Flag catalog | Medium: locking out Prosohm modules | 3 |
| Subscription state attached to `tenants.edition` | No billing | P3 signup | Commercial, not technical, until a provider is chosen | 3 |
| Per-tenant backup and restore | One file backup is not a tenant restore | Postgres | Medium | 3 |
| Operator audit trail for cross-tenant support | Impersonation exists as a claim | P0 | High if support can see all tenants without a record | 3 |

### P4 — Advanced capabilities

| Item | Reason | Dependencies | Risk | Phase |
| --- | --- | --- | --- | --- |
| Custom fields | Not in the model | Stable entities | Schema complexity | 4 |
| Customer and vendor portals | Flags exist; product does not | Auth for external users | High | 4 |
| Public API and webhooks as a sold feature | Tables exist (`api_keys`, `webhook_endpoints`) | Tenant binding | Medium | 4 |
| Generic report builder | Reports are code | P2 currency | High | 4 |
| Multi-company users | Not required for first sale | Membership table | High | 4 |

---

## N. Proposed implementation sequence

1. Document and test current Prosohm behavior (this audit is step 0). Do not rewrite modules.
2. Tenant binding and job context, still on one tenant, with the isolation tests extended to the HTTP header.
3. Secrets, disable auto-install, confirm OIDC test hook.
4. Postgres migration of the existing file; RLS on; Alembic baseline taken from that database; phase sync frozen.
5. File storage prefix and a pass over raw SQL and `without_tenant_filter`.
6. Finance reporting currency and payer enum, with a numerical regression against current INR totals.
7. Remove Prosohm fallbacks from exports and restrict seeds to the original tenant.
8. Second tenant in staging only. Exercise projects, timesheets, and finance. Fix leaks before any signup UI.
9. Signup, edition enforcement, then billing.
10. Portals, custom fields, and public API after a paying tenant has run on the hardened core.

Avoid a rewrite of projects or finance. The domain model is the asset. The gaps are boundaries, schema process, and company assumptions.

---

## O. Open questions

These cannot be answered from the repository alone.

1. Is `protrack.db` the production system of record, or is there already a Postgres deployment?
2. Is `PROTRACK_ENABLE_PG_RLS` on anywhere outside tests?
3. Is `PROTRACK_STRICT_SECURITY` on in the real production environment, and is `INTERNAL_RELEASE` still true?
4. Is the OIDC testing authorize path enabled in any deployed environment?
5. Which phase-sync seeds run on every boot and insert named teams, and has that already duplicated org rows?
6. Are uploads on the application server the only file store, and who can read that disk?
7. Is a second tenant already created through `/commercial/tenants` in the live database?
8. Should project stages stay the Prosohm engineering methodology for every future customer?
9. Is “invoice” always a line on an awarded quote for future customers, or will some need a standalone invoice?
10. What backup is actually run today, and was it tested as a restore?
11. Who may impersonate, and is that action written to `activities`?
12. Is there a licensing or data-processing agreement constraint that forbids putting other companies’ data in this database even after RLS?

---

## Inspection boundary

Reviewed directly: application entry and lifespan, configuration, session and tenant filter, commercial models and API, auth token contents, company and finance settings, FY calendar, job runner, Alembic baseline, API router list, frontend routes and API client, currency and payer enums, model table names across `app/models/`. Module behavior is taken from those routers, models, and the service names they call. Individual UI components were not clicked. The live database file was not queried and was not modified. Frontend unit-test runner was not executed. Counts of pytest modules are from the `tests/` tree (files appear once per test module; the workspace listing duplicated paths).
