# Phase 14 — Operational evidence and named approvals

Phase 14 extends the Phase 13 review package. It does not execute a cutover, migrate files, or migrate Finance or ticket data.

Opening the review seeds evidence requirements and six approval slots. Every requirement starts as `NOT_REQUESTED` and `UNASSIGNED`. Every approval starts as `NOT_ASSIGNED`. No submission, verification, or approval is created by seeding.

The assigned owner submits evidence. A later submission adds a version and keeps the earlier one. An administrator who is neither the owner nor the submitter records `VERIFIED`, `REJECTED`, or `INSUFFICIENT`. Critical requirements cannot be marked not applicable. A verified requirement sets the linked Phase 13 prerequisite's evidence flag. It does not mark that prerequisite verified and it does not record a GO.

Approvals are requested by an administrator and decided only by the named approver. The requester cannot decide the same request. One person cannot approve a second category. An approved cutover-authorization slot does not start a cutover. `GO` remains unavailable.

A submission, verification, rejection, or approval decision changes the package hash. A Phase 13 decision recorded against the previous hash is marked stale and kept.

The register is on the existing cutover review page at `/admin/settings/cutover-review`.

## Tests performed

`tests/test_cutover_evidence.py`, `tests/test_cutover_review.py`, and `tests/test_postgres_foundation.py` passed.

## Tests not performed

Browser use of the register, the full backend suite, the frontend build, and the PostgreSQL row-level-security matrix.
