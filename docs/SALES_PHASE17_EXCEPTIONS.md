# Phase 17 — Exception review

Verified on the local database after Phase 16: 755 customers, 746 `ACC-` accounts, 9 other customers, 269 sales profiles, 216 excluded source rows, 10 invalid parent references, and 0 parent links.

Exception review for batch `92ec7635-20f0-4318-a0ff-e49930a2ea24` opened 216 rows and 10 lookup-mapping rows. Customer count stayed 755. `ACC-000001` is an exception, not a customer. No parent link was filled from the workbook.

The 10 source values have no exact lookup or user match. All 106 unmatched owner cells are the literal `Unassigned`. No lookup or user was created.
