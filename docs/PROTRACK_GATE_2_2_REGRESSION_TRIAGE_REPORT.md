# Gate 2.2 regression triage

Date: 1 December 2026.

Gate 2.2 status: **PARTIAL**

This is not a release, a commit, or a deployment.

## 1. Executive summary

The 14 in-memory SQLite failures were traced to code, not to the lab database. Five were real defects or a test that did not carry tenant context into a thread. Those five now pass. Nine remain, and their assertions were not changed. The lab migration opt-in from Gate 2.1 is unchanged. `PROTRACK_PHASE4` was `1` for the re-run. No persistent database was opened.

## 2. Baseline and repository status

| Item | Value |
| --- | --- |
| Branch | `rca/shared-regression-recovery` |
| HEAD | `c7aafad77d924d17b07ed03570ace05ca7f404cd` |
| Ahead / behind | 14 ahead, 0 behind |
| Working tree | Dirty |

## 3. Test isolation verification

`tests/conftest.py` still builds `sqlite://` with `StaticPool`. It does not open `protrack.db`.

`tests/pg_phase4_support.py` still connects only when `PROTRACK_PHASE4` is exactly `migrate-lab`, and only to a loopback allowlisted database. This run set the variable to `1`. The re-run did not import the Phase 4 modules and did not call Alembic.

Every command below used that in-memory SQLite engine. Production was not contacted.

## 4. Failure inventory and classification

All 14 use the in-memory SQLite fixture. Each was reproduced in Gate 2.1 and again at the start of this gate, before the fixes below.

| Test | File | Failure | Class |
| --- | --- | --- | --- |
| `test_template_lookup_and_fy_start_available_to_report_viewers` | `tests/test_engineering_performance_report.py` | `MissingTenantContext` | APPLICATION DEFECT. Fixed. |
| `test_is_invoiced_yes_no_and_revenue_date` | `tests/test_quote_invoicing_notifier.py` | clear leaves `is_invoiced` true | APPLICATION DEFECT. Fixed. |
| `test_quote_invoiced_date_set_and_clear` | `tests/test_quote_manual_entry.py` | same | APPLICATION DEFECT. Fixed. |
| `test_two_simultaneous_assignments_of_one_slot_only_one_succeeds` | `tests/test_shift_aware_allocation.py` | `MissingTenantContext` in the worker | FIXTURE ISSUE. Fixed. |
| `test_two_simultaneous_requests_for_one_concurrent_right` | same | same | FIXTURE ISSUE. Fixed. |
| `test_quote_extract_reports_ocr_unavailable_for_scanned_pdf` | `tests/test_connected_protrack_wave45.py` | patch target missing | TEST DESIGN. Open. |
| `test_extract_quote_pdf_does_not_create_quote` | `tests/test_finance_quote_pdf_import.py` | same | TEST DESIGN. Open. |
| `test_quote_pdf_extract_previews_then_confirm_creates` | `tests/test_finance_wave1_closeout.py` | same | TEST DESIGN. Open. |
| `test_parse_prosohm_quote_golden_text` | `tests/test_prosohm_quote_pdf_import.py` | `2026-04-10` vs `10/04/2026` | TEST DESIGN. Open. |
| `test_receivables_ages_unpaid_invoice_into_bucket` | `tests/test_finance_wave1_closeout.py` | `aging_unavailable` vs `31_60` | UNRESOLVED. Open. |
| `test_receivables_drops_settled_quote_and_ages_old_invoice` | same | `aging_unavailable` vs `90_plus` | UNRESOLVED. Open. |
| `test_team_salary_includes_non_primary_billable_when_no_primary_home` | `tests/test_fixed_resource_overhead.py` | gross profit `0` vs `90000` | UNRESOLVED. Open. |
| `test_duplicate_week_skip` | `tests/test_historical_timesheet_import.py` | skipped rows `0` vs `1` | UNRESOLVED. Open. |
| `test_assets_commit_and_rollback_batch_only` | `tests/test_it_data_import.py` | committed batch did not contain `IT - 001` | UNRESOLVED. Open. |

## 5. Root cause analysis

### Tenant context

`RequestLoggingMiddleware` enters `isolated_request_tenant()`, which clears any tenant inherited from startup. Authenticated routes then set the tenant from the user in `get_current_user`. `GET /api/v1/settings/public` has no user. It calls `get_or_create_company_settings`, and `CompanySettings` is tenant-scoped, so the query raised `MissingTenantContext`. That is an application defect, not a missing fixture. The lookup route itself is authenticated and was not the failing call. The test reaches the public route immediately after the lookup.

The allocation race calls the service from `threading.Thread`. Context variables do not move to a new thread. The service correctly refuses to query without a tenant. The request path would already have set one. The test did not.

### Invoiced flag

`is_invoiced` on the quote is stored, and it is also derived. Setting it true with no ledger lines creates one invoice line noted `Migrated from invoiced flag`, then `sync_quote_cash_flags` sets the boolean from `total_invoiced > 0`. A later patch with `is_invoiced: false` saw those lines and ignored the boolean. The response therefore stayed true. Real invoice lines, and any quote that already has a payment, were not part of that path.

### Quote PDF

`extract_quote_pdf` no longer calls `extract_prosohm_quote_text`. It calls document intelligence. The three tests still patch the old name on `quote_pdf_import_service`, so `unittest.mock` raises before the import runs. `parse_prosohm_date` is documented to return ISO `YYYY-MM-DD`. The golden test still expects `10/04/2026`. Those tests do not match the current pipeline. The assertions were left as they are.

### Receivables aging

`payment_timing_status` buckets by due date. A line with no due date is `aging_unavailable`. The uncommitted receivables diff only adds `totals_status` for a missing conversion rate. It does not change the bucket. The tests still expect invoice-age buckets `31_60` and `90_plus`. The current definition and the tests disagree. The calculation was not changed.

### Salary

The failure is `gross_profit_inr == 0` against an expected `90000`. The salary assertion is the line before it. No payroll table was opened. The formula was not changed, because a zero gross-profit result was not traced to a single wrong operand in this pass.

### Imports

The historical import’s second run reported no skipped row. The IT commit did not leave an asset numbered `IT - 001`. Both use the in-memory database. Neither was changed.

## 6. Remediation performed

- `get_public_settings` reads company and branding inside `use_tenant(PROSOHM_TENANT_ID)`. The tenant filter stays on. The caller cannot pass another tenant.
- `update_quote` deletes invoice lines only when the caller sets `is_invoiced` false, there is no payment, and every line is the synthetic legacy note. Other invoice lines stay.
- The race helper starts each thread with `copy_context().run`, so the fixture tenant is present. The expected `blocked:409` / `ok` result was not relaxed.

## 7. Files changed

- `app/api/v1/settings.py`
- `app/services/finance/quote_import_service.py`
- `tests/test_shift_aware_allocation.py`
- `docs/PROTRACK_GATE_2_2_REGRESSION_TRIAGE_REPORT.md`
- `docs/PROTRACK_RELEASE_READINESS_AUDIT.md`
- `docs/PROTRACK_RELEASE_READINESS_ACTION_PLAN.md`

## 8. Test results

Command: `python -m pytest` on the guard, the 14 failures, `test_customer_lifecycle.py`, and `test_finance_currency_rollup.py`.

Environment: `PROTRACK_PHASE4=1`. Backend: in-memory SQLite from `conftest.py`. No Alembic. No lab connection.

Result: **13 passed, 9 failed, 0 skipped**, 110 warnings, 43.94 seconds.

Passed includes the five repaired tests, the four lab-guard tests, customer lifecycle, and currency rollup. The nine names in the failure table above failed again with the same assertions.

## 9. Remaining failures

The nine open rows in section 4. The four PostgreSQL failures from Gate 2 were not run.

## 10. Release blocker status

| ID | Status | What it still needs |
| --- | --- | --- |
| RR-01 | Open | An approved commit. The tree is dirty. |
| RR-02 | Open | An architectural decision on startup sync versus Alembic. |
| RR-04 | Open | Backup and restore on a copy. An operations owner. |
| RR-05 | Open | Host configuration. An infrastructure owner. |
| RR-06 | Open | Nine SQLite failures, the unrerun PostgreSQL tests, lint, and Playwright. |
| RR-11 | Open | Live finance sign-off. A finance owner. Aging and gross-profit tests are not signed off. |

None of these blockers is closed.

## 11. Recommendation for the next gate

Do not start Gate 3. The next preparation step is a decision on the nine open tests: which expectations match the current finance and import rules, and which are defects. Do not set `PROTRACK_PHASE4=migrate-lab` for that work. Do not commit until that decision and a release-scope approval exist.

## Database access

No persistent database was read or modified. Production was not accessed.
