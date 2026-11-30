# Phase 16 — Controlled initial sales import

Source workbook: `Prosohm_Global_Sales_Database_v62_Repaired.xlsx`.
SHA-256 `3d2ccecdc16ec801dc162ae259dcad814a0bcf776b6e3f9fb53548cb15dd388b`. Version v62. Worksheet Company Discovery.

Pre-import backup: `%LOCALAPPDATA%\protrack-pg\rehearsal\protrack-phase16-pre-import.db`. Integrity check ok. 9 customers.

Gate: REQUIRES MANUAL REVIEW. No duplicate, missing, or invalid Account IDs. No circular parents. No Account ID already stored under a different company name. Scope executed: new records only.

Batch `92ec7635-20f0-4318-a0ff-e49930a2ea24`. Status COMPLETED WITH WARNINGS. Reconciliation RECONCILED WITH WARNINGS.

962 source rows. 746 inserted. 0 updated. 0 existing matches skipped. 206 left in review. 10 rejected because the parent value is not an `ACC-` ID. 0 failed. Customer count 9 before, 755 after. 746 codes match `ACC-%`. No duplicate codes.

`ACC-000247` was inserted as React Tool & Mold Inc. `ACC-000001` and `ACC-000972` stayed out: the first shares a website domain and has unmatched lookup values, and the second has an unmatched relationship status and owner. Parent references were not imported. Existing customers were compared before and after and were unchanged.

The import can be repeated only for a batch that has not already been executed. `scripts/phase16_execute_import.py` returns without writing when this workbook hash is already imported.
