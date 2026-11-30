# Phase 13 — Human readiness review

Phase 13 records a human review of the existing Phase 12 package. It does not execute a cutover, migrate files, or migrate Finance or ticket data.

The review is Admin-only at `/api/v1/cutover-review` and `/admin/settings/cutover-review`. Opening the review creates revision 1 as `NOT_ASSIGNED`. No reviewer is invented. The assigned reviewer must be an active Admin in the same tenant. Only that reviewer can change status, review evidence, comment, or record a decision.

Evidence for CP-01 through CP-20 is copied from Phase 12 and stored with `evidence_complete = false`. A document reference is not verification. `VERIFIED` is refused. `READY_FOR_DECISION` is refused while any critical item is unverified. `GO` is refused by the API for this package. `NO-GO`, `DEFERRED`, and `REJECTED` can be recorded by the assigned reviewer and are not overwritten. Reopen creates the next revision and keeps prior decisions. A decision whose stored package hash no longer matches is marked stale and audited as `decision_invalidated`.

Lab databases that were at `004_restrict_bind` were upgraded to `005_cutover_review`: `protrack_empty`, `protrack_auth_synth`, `protrack_phase4`, `protrack_rehearsal`, `protrack_phase10`, and `protrack_phase10_restore`. Phase 9 evidence databases and the loader databases were not upgraded. The live SQLite file was not opened.

## Tests performed

- `tests/test_cutover_review.py`: non-admin denial, reviewer assignment, missing-evidence refusal, GO refusal, NO-GO, DEFERRED, REJECTED, no overwrite, revision history, stale detection. PASS.
- `tests/test_postgres_foundation.py`: PASS against the updated head revision.

## Tests not performed

Browser use of the review page, the full backend suite, the frontend build, the PostgreSQL RLS matrix, and any production workflow.
