# ProTrack Gate 2.3 — Remaining regression resolution

Date: 1 December 2026. Branch `rca/shared-regression-recovery`. HEAD `c7aafad77d924d17b07ed03570ace05ca7f404cd` (ahead of origin by 14). Working tree remains dirty. Nothing was committed, pushed, merged, tagged, or deployed.

## 1. Executive summary

The nine in-memory SQLite failures left by Gate 2.2 were reproduced and resolved. Seven were stale tests against a current, documented contract. Two were application defects: historical timesheet import ignored its own duplicate-week action, and IT asset import discarded source asset numbers when a row had a model and no make.

Revalidation of the nine tests, plus the surrounding quote-PDF, receivables, historical-import, and IT-import tests that share those paths, passed on an isolated in-memory SQLite database. `PROTRACK_PHASE4` stayed `1`. No persistent database was opened for migration. Gate 3 stays blocked. RR-01, RR-02, RR-04, RR-05, RR-06, and RR-11 stay open.

## 2. Safety verification

Gate 2.1 guards were left in place. Lab migration still requires the exact value `PROTRACK_PHASE4=migrate-lab`, a loopback host, and a database name in `{protrack_phase4, protrack_test}`. This gate did not set `migrate-lab` and did not run the Phase 4 or RLS modules.

The shell `DATABASE_URL` scheme is `sqlite` and does not contain `192.168.20.254`. Pytest uses the in-memory engine from `tests/conftest.py` (`sqlite://` with `StaticPool`). The IT fixture read is the existing local workbook `docs/migration-sources/split/01_Assets.xlsx`. It was not written back. No production host, production database, or customer financial extract was used.

## 3. Branch, HEAD, and working tree

- Branch: `rca/shared-regression-recovery`.
- HEAD: `c7aafad77d924d17b07ed03570ace05ca7f404cd`.
- The tree was already dirty from Stages 1–6 and Gates 2, 2.1, and 2.2. Those changes were not reset, cleaned, stashed, or overwritten.
- Generated files `data/health_history.json` and `docs/IT_IMPORT_RESULT.md` stay out of the release scope. `sync.ffs_db` and `app/api/v1/__pycache__/router_factory.cpython-313.pyc` stay out as well.

## 4. Test environment

- Python: `C:\ProgramData\miniconda3\python.exe`.
- `PROTRACK_PHASE4=1`.
- Database: in-memory SQLite from the test fixture. Not `protrack.db`. Not the lab database.
- Playwright was not run.

## 5. Nine-failure inventory

| # | Test | File | Failure seen at Gate 2.2 | Actual vs expected | Reproduced | Root cause |
|---|---|---|---|---|---|---|
| 1 | `test_quote_extract_reports_ocr_unavailable_for_scanned_pdf` | `tests/test_connected_protrack_wave45.py` | `AttributeError`: `extract_prosohm_quote_text` is not on the importer | Patch target missing | Yes | Stale mock |
| 2 | `test_extract_quote_pdf_does_not_create_quote` | `tests/test_finance_quote_pdf_import.py` | Same missing patch target | Extract never reached the parser | Yes | Stale mock |
| 3 | `test_quote_pdf_extract_previews_then_confirm_creates` | `tests/test_finance_wave1_closeout.py` | Same missing patch target | Confirm path was not reached | Yes | Stale mock |
| 4 | `test_parse_prosohm_quote_golden_text` | `tests/test_prosohm_quote_pdf_import.py` | `quote_date` | `2026-04-10` vs `10/04/2026` | Yes | Stale expectation |
| 5 | `test_receivables_ages_unpaid_invoice_into_bucket` | `tests/test_finance_wave1_closeout.py` | `aging_bucket` | `aging_unavailable` vs `31_60` | Yes | Fixture omitted due date |
| 6 | `test_receivables_drops_settled_quote_and_ages_old_invoice` | `tests/test_finance_wave1_closeout.py` | `aging_bucket` | `aging_unavailable` vs `90_plus` | Yes | Fixture omitted due date |
| 7 | `test_team_salary_includes_non_primary_billable_when_no_primary_home` | `tests/test_fixed_resource_overhead.py` | `gross_profit_inr` | `0.0` vs `90000.0` | Yes | Stale pipeline definition |
| 8 | `test_duplicate_week_skip` | `tests/test_historical_timesheet_import.py` | `rows_skipped` | `0` vs `1` | Yes | Duplicate check default off |
| 9 | `test_assets_commit_and_rollback_batch_only` | `tests/test_it_data_import.py` | `IT - 001` not stored | First stored number was `IT - 058` | Yes | Model without make aborted the row |

## 6. Root cause for each failure

### Quote PDF (1–3)

`extract_quote_pdf` calls `DocumentIntelligenceService.analyze_quote_document`, which calls `extract_raw_document_text` in `document_intelligence_service`. It does not call `extract_prosohm_quote_text`. The three tests patched that removed name, so the real parser never saw the golden text. The OCR test's meaningful check is still that a payload with no usable text layer, and OCR unavailable, reports `OCR_UNAVAILABLE_MESSAGE`, `ocr_used` false, and `text_extractable` false. That path is `extract_pdf_text` then `extract_text_with_optional_ocr`.

### Date (4)

`parse_prosohm_date` documents ISO `YYYY-MM-DD`. It tries `%d/%m/%Y` before `%m/%d/%Y`. `10/04/2026` is 10 April 2026, so the parser returns `2026-04-10`. A day greater than 12 cannot be read as a month. There is no locale switch. Other quote tests already expect ISO dates (`2026-09-03`). Finance, invoices, and imports consume the ISO value.

### Receivables (5–6)

Aging is due-date based. `aging_bucket_for_due_date` returns `aging_unavailable` when `due_date` is missing, then `1_30_overdue`, `31_60_overdue`, `61_90_overdue`, or `90_plus_overdue`. `FinanceReceivablesSection` labels those overdue buckets and shows “Aging unavailable”. `receivables_service` method notes say outstanding lines are aged by invoice due date. The tests posted `line_date` and put the invoice number in `notes`, and they did not send `due_date` or `invoice_number`. `days_outstanding` is still days since `line_date`. Aggregate keys `31_60` and `90_plus` are filled from the overdue buckets and remain in the response for the existing finance section.

### Salary gross profit (7)

`_team_rollups` stores the passed pipeline amount on `quote_revenue_inr`. Period revenue is calendar-month awards plus retainer, and the function comment says that is not the open quote pipeline. This team has no July 2026 award, so `monthly_revenue_signal_inr` and `gross_profit_inr` are 0. Salary of 60,000 is still included in operating cost, and net is gross minus that cost. The old assertion treated pipeline revenue minus pipeline cost as gross profit. The formula was not changed.

### Historical import (8)

The second job completed with `duplicate_check_disabled: true` and `rows_skipped: 0`. `TimesheetImportRunRequest.ignore_duplicate_check` defaulted to `True`, and `ImportContext` did the same. `duplicate_week_action=skip` is the request default, and the import UI sends that action without sending the ignore flag. With the check disabled, week detection and the per-row duplicate key never run, so a second import of the same week is inserted again. That contradicts the default skip action. Folder and master bulk imports keep their own explicit ignore flag and were not changed.

### IT asset import (9)

Analyze already showed `IT - 001` for the first Assets row. Commit of that row raised `Make is required when specifying a model.` The workbook has `model_number` (`55UQ9000PSD`) and no make column. The row was counted as skipped, and the first persisted number was `IT - 058`. The make requirement remains for interactive asset create. Import was dropping the source asset number for a master-data link the source file cannot supply.

## 7. Fixes implemented

- Historical single-file import now checks duplicates unless the caller sets `ignore_duplicate_check` true. Defaults changed in `TimesheetImportRunRequest`, `ImportContext`, and resolution load. `duplicate_week_action=skip` now skips a week that already has entries or a completed import history row.
- IT import commit passes `allow_model_without_make=True` into `create_asset`. `resolve_masters_for_asset` keeps the model as free text and does not create a model master when make is absent. Interactive create still rejects a model without a make.

No finance formula, aging rule, or date parser was changed.

## 8. Tests changed and why

- Quote PDF tests patch `document_intelligence_service.extract_raw_document_text` and return the golden text as a `RawExtraction`. The deterministic parser, customer match, and “no Quote row created” assertions are unchanged. The OCR test no longer patches the removed function. It still requires the unavailable-OCR warning.
- Golden quote date expects `2026-04-10`. The same test now locks `parse_prosohm_date("10/04/2026")` and `parse_prosohm_date("13/04/2026")`.
- Receivables fixtures send `due_date` equal to `line_date` and `invoice_number`. Row buckets are `31_60_overdue` and `90_plus_overdue`. Outstanding, paid, days outstanding, settled-quote exclusion, and aggregate `31_60` / `90_plus` amounts stay asserted.
- Salary test keeps the 60,000 salary assertion and the net-equals-gross-minus-operating assertion. It expects pipeline revenue to remain on `quote_revenue_inr`, period revenue and gross profit to be 0 with no award in the month, and net to be lower than gross because salary is in operating cost. `90000` was not hardcoded.

The IT commit assertion was not weakened. It still requires a stored asset number `IT - 001`.

## 9. Tests added

No new test file. The golden date test gained the day-first and day-greater-than-12 checks. The existing historical skip test and the existing IT commit test are the regression checks for the two defects.

## 10. Tests executed and results

Isolated SQLite, `PROTRACK_PHASE4=1`.

- Nine original tests, together with the other tests in `test_finance_quote_pdf_import.py` and `test_finance_wave1_closeout.py`: **12 passed** in 27.41s.
- `tests/test_historical_timesheet_import.py` and `tests/test_it_data_import.py`: **16 passed** in 45.17s. This includes the duplicate-week skip test and the asset commit/rollback test after the application fixes.

The full application suite was not run. PostgreSQL and Playwright were not run.

## 11. Failures remaining

None of the nine Gate 2.2 failures remain. Failures outside this set were not re-run and are not claimed closed.

## 12. Limitations

- The full pytest suite from Gate 1 (19 failed) was not repeated. Only the nine failures and their immediate modules were revalidated.
- PostgreSQL behaviour of these paths was not executed.
- ESLint and Playwright remain as recorded in Gate 1.
- Bulk folder and master historical imports still default to ignoring duplicate checks. That is a separate entry point from the single-file import the UI and this test use.
- A model imported without a make is stored as text and is not linked to an `AssetModel` row. Creating that model from the asset screen still requires a make.

## 13. Database and production safety

No production host was contacted. No persistent database was migrated. `PROTRACK_PHASE4` remained `1`. The IT workbook was read only. Rollback in the IT test deletes only the batch created inside the in-memory database.

## 14. Updated RR blocker assessment

| ID | Status after Gate 2.3 |
|---|---|
| RR-01 Release baseline and Git scope | Open. HEAD is still `c7aafad`. The release diff is uncommitted. |
| RR-02 Schema synchronization architecture | Open. SQLite startup sync and the six PostgreSQL Alembic revisions are unchanged. |
| RR-04 Backup and restore verification | Open. No restore rehearsal was run. |
| RR-05 Production configuration and secrets | Open. Host configuration was not inspected. |
| RR-06 Test validation and coverage | Open. These nine failures are resolved on SQLite. The full suite, PostgreSQL, and Playwright are not green evidence. |
| RR-11 Finance sign-off | Open. Aging and gross-profit rules were verified in code and tests. They were not signed off against live finance data, and live data was not used. |

## 15. Gate 2.3 verdict

**PASS** for the nine remaining regressions.

Gate 3 stays **blocked**. This gate does not authorize a release, a commit, or a deployment.

## 16. Recommendation for the next gate

Do not start Gate 3. The next useful step is a release-scope decision: which dirty files belong in the candidate revision, then a named commit of that scope. After that, RR-02, RR-04, and RR-05 still have to be demonstrated on a non-production PostgreSQL target before any deployment plan. A later full isolated pytest run can confirm nothing outside these nine tests regressed. It is not a substitute for those blockers.
