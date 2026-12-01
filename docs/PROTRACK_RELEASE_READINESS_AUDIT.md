# ProTrack release readiness audit

Date: 1 December 2026. Audit only. No application code, configuration, database record, migration, or deployment was changed.

Overall recommendation: **NOT READY**

## 1. Executive summary

The developer workspace builds a FastAPI and React application, and a focused backend suite passed on an in-memory database. That is not a release baseline.

The current branch is 14 commits ahead of its remote and has a dirty working tree that includes the Enterprise Usability work from Stages 1–6. There is no release tag. Schema changes are applied by more than 100 startup schema-sync modules, while Alembic has six PostgreSQL-only revisions. The deploy notes still allow SQLite for the current host, and the application refuses a non-PostgreSQL URL when production security is enforced. Production hosting, backups, restore, monitoring, and the person who may deploy were not verified, because this audit did not connect to production.

## 2. Audit scope

In scope: the repository on branch `rca/shared-regression-recovery`, local configuration examples, deploy files, tests that use an isolated database, and a frontend typecheck that does not emit files.

Out of scope: production, IIS, live data changes, migrations, dependency installs, commits, and Gate 2 remediation.

## 3. Audit methodology

Commands and files were read. Secrets in `.env` were not opened and are not copied here. Tests listed in section 9 were executed. Tests that were not executed are marked as not run. Earlier stage reports were used only as prior local evidence, not as production proof.

## 4. Current repository baseline

| Item | Evidence |
| --- | --- |
| Branch | `rca/shared-regression-recovery` |
| HEAD | `c7aafad77d924d17b07ed03570ace05ca7f404cd` |
| Remote | 14 commits ahead of `origin/rca/shared-regression-recovery`. Not pushed in this audit. |
| Tags | None. |
| Working tree | 49 status lines. `git diff --stat` reported 39 files changed, 511 insertions, 526 deletions, plus untracked stage documents and new frontend components. |
| Application version | Backend default `PROTRACK_APP_VERSION=1.0.0`, `PROTRACK_RELEASE_CANDIDATE=RC5`. Frontend `package.json` is `1.0.0-rc5`. The frontend example file still says RC4. |

This working tree is not a clean, identifiable release. Stages 1–6 are not committed as one reviewed revision.

Recent committed history on HEAD is sales, currency, tenant, and financial-reporting work. The usability changes sit on top of that as uncommitted edits.

## 5. Application architecture

### Frontend

- React 19, React Router 7, MUI 9, TanStack Query, Axios, Vite 8, TypeScript 6.
- Dev server proxies `/api` to `127.0.0.1:8000`. Production build script is `tsc -b && vite build`. That build was not run in this audit.
- Routes and role visibility live in `frontend/src/App.tsx` and `frontend/src/utils/permissions.ts`.
- Frontend variables in the example file: `VITE_API_URL`, `VITE_APP_URL`, `VITE_APP_VERSION`, `VITE_RELEASE_CANDIDATE`, `VITE_RELEASE_LABEL`, `VITE_INTERNAL_RELEASE`, `VITE_DEV_API_PROXY`.
- Browser support is whatever the current Vite and MUI targets emit. No compatibility matrix was found.

### Backend

- FastAPI 0.136.3, SQLAlchemy 2.0.50, Alembic 1.18.5, Uvicorn, Pydantic, PyJWT HS256, bcrypt.
- API prefix `/api/v1`. A public router is mounted at `/api/public/v1`.
- `get_current_user` and `require_module_action` enforce login and module actions on the API. Frontend hiding is not the only control.
- Access tokens expire after 480 minutes unless `PROTRACK_ACCESS_TOKEN_EXPIRE_MINUTES` is set. Idle timeout defaults to off.
- Default database URL is `sqlite:///./protrack.db`. PostgreSQL is supported through `psycopg2` and optional row-level security.
- Schema for the running SQLite app is also created and altered by `app/db/phase*_schema_sync.py` at startup. About 113 of those modules exist. Alembic is not the only migration path.
- Background work can run in process or through `python -m app.jobs.runner --loop`.
- Uploads are not mounted as a public static directory. `PROTRACK_UPLOAD_DIR` must be writable.
- Startup refuses production and staging when the signing key is missing or still the development default, the encryption key is empty, `INTERNAL_RELEASE` is true, or `DATABASE_URL` is not PostgreSQL using the application role.

### Infrastructure known from the repository

- Database: SQLite file for local development. PostgreSQL is the enforced target when production security is on. The live production engine was not inspected.
- Files: `uploads`, import roots, and `Backups/`.
- Exports use openpyxl. PDF import uses pdfplumber and pypdf. OCR is optional and off unless tesseract and poppler are installed.
- Mail uses SMTP settings encrypted with `PROTRACK_ENCRYPTION_KEY`.
- Optional external AI calls when `AI_PROVIDER` is not `heuristic`.
- Docker path: `deploy/docker-compose.yml` and `deploy/Dockerfile` (Python 3.13, port 8000). This image was not built in this audit.
- Documented ports: frontend 5173, API 8000. Production ports and proxy were not verified.
- Earlier documents name an IIS host. This audit did not connect to it. Treat that host as unverified.

## 6. Module-level assessment

Assessment is from code, existing tests, and the Stage 1–6 developer reports. It is not a fresh click-through of every workflow.

| Module | Assessment |
| --- | --- |
| Projects | Planning Board and Projects List share one sidebar entry. Creation, dates, milestones, filters, and permissions have tests. Stage 2 browser check was partial because the Planning Board role account is absent. |
| Workforce | Workload, Resource Planning, and Calendar share one entry. Scheduling math was not changed in Stages 3–6. Two Playwright assertions fail in strict mode and were left unchanged. Restricted workforce users were not signed in. |
| Timesheets | Entry, approval, hours, and Excel export exist in services and tests. This audit did not submit or export a live timesheet. |
| Analytics | `/analytics` lists existing report tabs. Calculations and export endpoints were not changed in Stage 4. Catalog permission tests passed earlier and the report-authorization file passed in this audit. |
| Finance | Currency rollup and finance tests passed on the isolated database. Developer `protrack.db` had no quotes when Stage 1 was checked. Live awarded totals and imports were not reconciled here. |
| HR | Six HR pages share one entry. Performance, skills, org chart, and Help Desk stay separate. HR process tests passed. Sensitive-data review was code-level only. |
| Sales | Accounts, contacts, portfolio, and work queue share one entry. Quotations remain outside this navigation, consistent with the Zoho boundary described in the sales header. Isolated sales tests passed. A full customer import was not run. |
| IT | Asset, numbering, import, and assignment tests exist. They were not re-run in this audit. The computers Playwright spec was not run. |
| Admin | User, role, import/export, settings, backup, and audit tools exist. Admin backup can copy the live database. That action was not used. These tools are high impact on a production host. |

## 7. Security assessment

| Finding | Level | Notes |
| --- | --- | --- |
| API checks the user and module action | Informational | `app/api/auth_deps.py`. Direct API calls are not left to the React route guards. |
| JWT in HS256, 8-hour default | Medium | A stolen token remains valid until expiry. Idle timeout is off by default. |
| Development signing key | High if deployed | `DEV_DEFAULT_SECRET_KEY` is in source. Production startup is written to refuse it. The live host’s environment was not read. |
| `INTERNAL_RELEASE` defaults true | High for a production boot that is not in enforced mode | Forced password change is skipped. Enforced production security refuses this flag. A development-mode process on a shared host would not. |
| CORS allows configured origins with credentials | Medium | Defaults include localhost and the configured frontend URL. Production origins were not verified. |
| Uploads are not public static files | Informational | Comment and route in `app/main.py`. |
| Rate limit on auth defaults to 10/minute | Informational | Depends on slowapi being present. |
| PostgreSQL RLS is off unless `PROTRACK_ENABLE_PG_RLS` is set | High for a second tenant | Prior phase docs record that `protrack_app` can still set tenant context. Single-company use was previously accepted, not re-proved here. |
| Admin impersonation | Medium | Token payload can carry an impersonator id. A reason is not required. |
| Logs | Not fully assessed | Request logging middleware exists. This audit did not sample production logs for secrets. |
| Playwright setup | High if run against the developer database without the skip flag | Global setup runs a script that rewrites the admin account. It was not run in this audit. |

No exploit, brute force, or production login was attempted.

## 8. Database and data integrity

- Local default is SQLite. Version of the file engine was not queried, because that would open `protrack.db` for no schema change and was not required to classify the risk.
- ORM is SQLAlchemy 2. Tests use `sqlite://` with `StaticPool`, not `protrack.db`.
- Alembic head in the repository is `006_operational_evidence`, and that revision raises unless the dialect is PostgreSQL.
- The SQLite application depends on phase schema-sync functions. Those are not the same history as the six Alembic revisions.
- Foreign keys and transactions exist in the ORM models. SQLite foreign-key enforcement depends on the connection pragma. This audit did not inspect the live pragma.
- Backup code can copy SQLite files or run `pg_dump` for PostgreSQL into `Backups/`. No backup was taken. No restore was performed. There is no evidence in this workspace of a current production backup or a successful restore drill against today’s data.
- Deploying this tree onto a database that has not run the same startup sync, or onto PostgreSQL without a rehearsed migration, can miss columns or apply a different shape than the developer file.

The migration process is not reliable enough to call release-ready. It is split, and the production path has not been rehearsed on this revision.

## 9. Testing assessment

| Check | Executed | Result | Release relevance |
| --- | --- | --- | --- |
| `npx tsc -p tsconfig.app.json --noEmit` | Yes | Exit 0. npm printed an unrelated `devdir` warning. | Frontend typecheck only. Not a production bundle. |
| `vite build` | No | Not run. | Required before a frontend publish. |
| `eslint` | No | Not run. | Useful, not a release gate by itself. |
| pytest subset below | Yes | 95 passed, 593 warnings, 229.56s, exit 0 | Isolated API coverage for security, access, finance currency, customers, planning board, project lifecycle, HR process, sales profile, sales work queue, report authorization, and EBMP finance. |
| Remaining `tests/test_*.py` | No | 261 test modules exist. Most were not run. | Full-suite result is unknown. |
| PostgreSQL and RLS tests | No | They need a local Postgres that this audit did not start. | Required before a Postgres cutover. |
| Playwright `login.spec.ts`, `resource-planning.spec.ts`, `it-computers.spec.ts` | No | Not run. Earlier resource-planning run had two strict-mode locator failures. Setup would rewrite the admin user unless skipped. | Browser release evidence is incomplete. |

The executed pytest files were `test_production_security.py`, `test_access_control.py`, `test_finance_currency_rollup.py`, `test_customer_lifecycle.py`, `test_planning_board.py`, `test_project_lifecycle.py`, `test_hr_process_control.py`, `test_sales_profile.py`, `test_sales_work_queue.py`, `test_report_authorization.py`, and `test_ebmp_finance.py`.

Warnings are deprecations (`datetime.utcnow`). They did not fail the run.

## 10. Environment and deployment assessment

Developer start path, from the repo: API with uvicorn on port 8000, frontend with `npm run dev` on port 5173. This audit did not restart either process.

| Production item | Status |
| --- | --- |
| Hosting architecture | DOCUMENTED BUT NOT VERIFIED. Older docs describe one IIS host. Not opened. |
| Frontend hosting | UNKNOWN for the current build. |
| Backend hosting | UNKNOWN for the current build. |
| Database hosting and version | UNKNOWN. Local default is SQLite. Enforced production security requires PostgreSQL. |
| Deployment method | DOCUMENTED BUT NOT VERIFIED. Docker and a manual API start exist. The current host procedure was not executed. |
| Authentication configuration | UNKNOWN on the host. Code defaults are not proof of the host. |
| Domain and SSL | DOCUMENTED BUT NOT VERIFIED. Example URLs are `protrack.prosohm.com` and `api.protrack.prosohm.com`. |
| Network | UNKNOWN. |
| Environment variables | UNKNOWN on the host. Names are in `.env.example` and `app/core/config.py`. Values were not read. |
| File storage | UNKNOWN on the host. Code expects `PROTRACK_UPLOAD_DIR`. |
| External integrations | UNKNOWN whether SMTP, FX, or AI are enabled in production. |
| Backup strategy | DOCUMENTED BUT NOT VERIFIED. Admin backup and a written daily `pg_dump` plan exist. No current dump was checked. |
| Restore | NOT ASSESSED on this revision. Prior lab restores are not this release. |
| Monitoring | UNKNOWN. |
| Logging | UNKNOWN outside the developer process. |
| Recovery process | DOCUMENTED BUT NOT VERIFIED. Alembic downgrade is not the rollback. Restore is a dump plus the previous build. |
| Deployment owner | UNKNOWN. |

## 11. Release risk register

### RR-01 Dirty release baseline

Area: repository. The branch is ahead of origin and the usability work is uncommitted. Evidence: `git status`, `git rev-list`. Level: **HIGH**. Impact: the bytes that would be deployed are not one reviewed commit. Blocks release: yes. Further validation: commit and tag only when a human asks for that.

### RR-02 Split schema history

Area: database. Alembic stops at six PostgreSQL revisions. SQLite evolves through startup schema sync. Evidence: `alembic/versions`, `app/db/phase*_schema_sync.py`. Level: **CRITICAL**. Impact: a deploy can miss columns or apply a different shape than the developer database. Blocks release: yes. Further validation: a migration rehearsal on a copy, not on production.

### RR-03 SQLite versus enforced PostgreSQL

Area: deployment. `deploy/README.md` says production may keep SQLite. `security_config_problems()` refuses a non-PostgreSQL URL when production security is enforced. Level: **HIGH**. Impact: the documented host and the current guard do not describe the same database. Blocks release: yes, until one target is chosen and proved. Further validation: confirm the live engine without changing it.

### RR-04 No proved backup or restore for this revision

Area: operations. Backup code exists. No backup or restore was performed. Level: **CRITICAL**. Impact: a bad deploy has no demonstrated way back. Blocks release: yes.

### RR-05 Production configuration unknown

Area: environment. Secrets, `INTERNAL_RELEASE`, CORS, upload path, and SMTP were not read from the host. Level: **HIGH**. Impact: a correct code guard does not prove the host is set correctly. Blocks release: yes.

### RR-06 Incomplete automated evidence

Area: tests. 95 isolated tests passed. The rest of the suite, the frontend bundle, Postgres tests, and Playwright were not run. Level: **HIGH**. Impact: regressions outside the subset are unknown. Blocks a full release claim: yes. Does not by itself mean those areas are broken.

### RR-07 Long-lived tokens and impersonation

Area: security. Eight-hour tokens, idle timeout off, impersonation without a stored reason. Level: **MEDIUM**. Impact: a stolen admin session or an unrecorded impersonation. Blocks release: no, if accepted in writing for a single-company internal host. Needs a decision.

### RR-08 Shared database role can select tenant context

Area: security. Recorded in the Phase 7–11 docs. Not retested here. Level: **HIGH** if a second tenant or a leaked database credential is in scope. **MEDIUM** for the current single-company acceptance, which has not been reconfirmed. Blocks a multi-tenant release: yes.

### RR-09 Playwright admin rewrite

Area: test safety. `frontend/e2e/global-setup.ts` rewrites the admin account unless `E2E_SKIP_ADMIN_ENSURE=1`. Level: **MEDIUM**. Impact: a careless browser run changes the developer admin. Blocks release: no. Do not point that setup at production.

### RR-10 Version label drift

Area: release identity. Package is RC5. The frontend example still says RC4. Level: **LOW**. Impact: the wrong label on a build. Blocks release: no.

### RR-11 Finance not proved on live quotes

Area: finance. Isolated currency tests passed. Stage 1 reported no quotes in the developer database and did not read production. Level: **HIGH**. Impact: awarded and INR totals on the real book are unverified for this tree. Blocks finance sign-off: yes.

### RR-12 Restricted roles not exercised

Area: permissions. Designer, surfacer, and engineering-manager browser sessions were not available in earlier stages. Level: **MEDIUM**. Impact: a nav or API regression for those roles can pass an admin-only check. Blocks a full permission claim: yes.

## 12. Release readiness scorecard

| Item | Result | Evidence |
| --- | --- | --- |
| Code baseline | FAIL | Dirty tree, 14 unpushed commits, no tag. |
| Frontend build | NOT ASSESSED | Typecheck passed. `vite build` was not run. |
| Backend stability | PARTIAL | Focused tests passed. Full suite was not run. The API process was not restarted. |
| Automated testing | PARTIAL | 95 passed. Playwright, Postgres, and the rest of pytest were not run. |
| Authentication | PARTIAL | JWT and lockout code exist. Host configuration was not read. |
| Authorization | PARTIAL | API module checks exist and access-control tests passed. Restricted browsers were not signed in. |
| Database integrity | PARTIAL | Isolated tests passed. Live file and production were not reconciled. |
| Migration readiness | FAIL | Two mechanisms. Alembic is PostgreSQL-only. No rehearsal on this revision. |
| Backup readiness | FAIL | Not demonstrated for this revision. |
| Restore readiness | NOT ASSESSED | No restore was attempted. |
| Configuration management | PARTIAL | Example files and startup guards exist. Host values are unknown. |
| Secrets management | PARTIAL | Production boot refuses empty secrets. Host values were not verified. The development default remains in source. |
| Production infrastructure | NOT ASSESSED | Not connected. |
| Deployment procedure | PARTIAL | Written for Docker and a manual API. Not executed. |
| Rollback procedure | PARTIAL | Written as restore plus previous build. Not rehearsed. Downgrade is refused by current revisions. |
| Monitoring | NOT ASSESSED | |
| Logging | NOT ASSESSED | Middleware exists. Host logs were not sampled. |
| Critical module workflows | PARTIAL | Covered by code and a subset of tests. Not clicked end to end in this audit. |
| Financial calculations | PARTIAL | Isolated tests passed. Live quotes were not validated. |
| HR data security | PARTIAL | Permission tests exist. No data-access review on the host. |
| Import/export reliability | NOT ASSESSED | Not executed. |
| Browser and layout validation | PARTIAL | Stages 2–6 checked selected pages. This gate did not repeat that. |
| Production validation plan | PARTIAL | Gates are proposed in the action plan. They have not been run. |

No percentage score is assigned.

## 13. Mandatory remediation

1. Choose the production database engine and make the deploy notes match `security_config_problems()`.
2. Rehearse schema update and rollback on a copy. Do not use production for the rehearsal.
3. Take and restore a backup of that copy, including uploads.
4. Identify the commit or tag that will be deployed. Do not deploy a dirty tree.
5. Confirm host environment names are set, without copying secret values into git: signing key, encryption key, `INTERNAL_RELEASE=false`, database URL role, upload directory, CORS, trusted hosts.
6. Run the frontend production build and the agreed backend suite on that same revision.
7. Name the deployment owner and the rollback decision maker.

## 14. Recommended remediation

- Run the full pytest suite and the three Playwright specs with the admin-ensure skip when the target is the developer database.
- Sign in with a non-admin role that already exists. Do not create users for the test.
- Reconcile finance totals on a copy of production data.
- Decide whether eight-hour tokens and impersonation without a reason are accepted.
- Align the RC4 example label with RC5.
- Leave optional UI restyles out of this release.

## 15. Unknowns and limitations

Production host, database version, secrets, backups, monitoring, and the deployment owner are unknown. The full test suite and the production bundle were not run. This audit did not open `protrack.db` and did not open the server named in older documents. Stage reports remain local evidence only.

## 16. Proposed release gates

Gate 2 prepares the chosen revision and closes the mandatory items. Gate 3 proves backup, restore, migration, and rollback on a copy. Gate 4 runs the validation suite against that copy. Gate 5 deploys only after written approval. Gate 6 watches the critical workflows. Gate 7 records sign-off. Detail is in `docs/PROTRACK_RELEASE_READINESS_ACTION_PLAN.md`. None of those gates were started.

## 17. Overall release recommendation

**NOT READY.** The developer typecheck and 95 isolated tests are not production approval. Release stays blocked until the baseline is identifiable, the database path is one rehearsed path, and backup plus restore are demonstrated on a copy.

## 18. Gate 2 remediation

Date: 1 December 2026. Detail is in `docs/PROTRACK_GATE_2_RELEASE_PREPARATION_REPORT.md`. Gate 2 status is **PARTIAL**. The release recommendation remains **NOT READY**.

### Addressed

- RR-10. Example release labels now say RC5.
- The admin security-policy response reports `is_internal_release()` instead of a hardcoded true.

### Partially addressed

- RR-01. The working tree was inventoried and left in place. No commit, branch, tag, or push.
- RR-02. Startup sync was traced. It runs only for SQLite, in the order listed in `app/main.py`, and a failed step does not stop startup. PostgreSQL startup only checks Alembic head. No schema rewrite and no migration of `protrack.db`.
- RR-03. `deploy/README.md` and `.env.example` now match the code: SQLite for development and test, PostgreSQL for every enforced environment. The live host engine is still unknown.
- RR-04. Backup and restore behaviour was read. A Gate 3 procedure is in the action plan. Nothing was backed up or restored.
- RR-05. Secrets were not opened. Host values remain unknown.
- RR-06. Frontend typecheck and `npm run build` passed. ESLint reported 155 errors and 57 warnings and was not changed. The backend suite finished 1538 passed, 19 failed, 6 skipped. Playwright was not run.
- RR-11. Finance behaviour was judged from the isolated suite. Live books were not opened. Several finance tests failed and were not edited.

### Unresolved blockers

RR-01, RR-02, RR-04, RR-05, RR-06, and RR-11 still block a release claim. RR-03 no longer has a documentation contradiction, and it still blocks deployment until the host engine is confirmed.

### Side effect

`PROTRACK_PHASE4` was already set in the developer shell. The existing Phase 4 helper then ran `alembic upgrade head` against the local lab database `protrack_phase4` on `127.0.0.1:54329`. That is not production and it is not `protrack.db`. Those tests still failed. No downgrade was attempted.

## 19. Gate 2.1

Status: **PARTIAL**. Detail is in `docs/PROTRACK_GATE_2_1_TEST_SAFETY_AND_SCOPE_REPORT.md`.

The lab migration ran because any value of `PROTRACK_PHASE4` was enough. The test helper now connects only when the value is exactly `migrate-lab`, the host is loopback, and the database name is allowlisted. With `PROTRACK_PHASE4=1`, the lab modules skipped and did not connect. The helper no longer removes `DATABASE_URL` from the test process.

Fourteen SQLite failures were reproduced. Four PostgreSQL failures were not re-run. Assertions and application finance logic were not changed. No persistent database was migrated in this gate.

`data/health_history.json` and `docs/IT_IMPORT_RESULT.md` are generated files in the dirty tree and are excluded from the release scope. A release branch is still not recommended until a commit of the intended scope is approved.

## 20. Gate 2.2

Status: **PARTIAL**. Detail is in `docs/PROTRACK_GATE_2_2_REGRESSION_TRIAGE_REPORT.md`.

Five of the 14 in-memory failures were fixed and re-checked: public settings now reads company data as the deployment tenant, clearing the invoiced boolean removes only the synthetic legacy invoice line, and the allocation race tests keep tenant context inside each thread. Nine failures remain. They were not patched. Aging buckets, salary gross profit, historical import, IT import, and the quote-PDF tests need a product or test-design decision. PostgreSQL was not run. `PROTRACK_PHASE4` stayed `1`. No persistent database was migrated.

## 21. Gate 2.3

Status: **PASS** for the nine failures left by Gate 2.2. Detail is in `docs/PROTRACK_GATE_2_3_REGRESSION_RESOLUTION_REPORT.md`. Gate 3 stays blocked.

Quote-PDF tests now patch the current text-extraction function. `10/04/2026` is 10 April under the documented day-first parser and is stored as `2026-04-10`. Receivables fixtures now send a due date, and row buckets are the due-date names (`31_60_overdue`, `90_plus_overdue`). Team gross profit stays calendar-month awards, not the open pipeline, so a team with no July award has gross profit 0 while salary still reduces net. Historical single-file import now honours `duplicate_week_action` unless duplicate checking is explicitly disabled. IT import keeps a source asset number when the row has a model and no make. Interactive create still requires a make.

Re-check on in-memory SQLite with `PROTRACK_PHASE4=1`: the nine tests passed, and the historical-import and IT-import modules passed (16 tests). The full suite was not run. RR-01, RR-02, RR-04, RR-05, RR-06, and RR-11 stay open.

## 22. Gate 2.4

Status: **PASS** for the blocker assessment. Detail is in `docs/PROTRACK_GATE_2_4_RELEASE_BLOCKER_CLOSURE_ASSESSMENT.md`. The application is not release-ready. Gate 3 stays blocked.

RR-01 is **PARTIAL**: the scope is classified and the tree is still dirty, so there is no release hash. RR-02 stays **OPEN**: SQLite startup has 139 steps across 114 schema-sync modules and continues after a failure; PostgreSQL only accepts Alembic head `006_operational_evidence`. RR-04 is **PARTIAL**: a temporary synthetic SQLite file was copied and restored; PostgreSQL and uploads were not. RR-05 is **PARTIAL**: the configuration checklist is written and the host was not opened. RR-06 is **PARTIAL**: a three-tier test order is written and the full suite was not repeated. RR-11 stays **OPEN**: a finance checklist exists and nobody has signed it. `deploy/README.md` no longer says PostgreSQL startup fills columns with phase sync.
