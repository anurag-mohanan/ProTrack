# Phase 15 — Sales import preparation

The source workbook is `Prosohm_Global_Sales_Database_v62_Repaired.xlsx` in Downloads. It was read and was not modified. SHA-256 `3d2ccecdc16ec801dc162ae259dcad814a0bcf776b6e3f9fb53548cb15dd388b`.

Company Discovery is the account sheet: 962 data rows, 56 headers. Account IDs are text values such as `ACC-000001`. The dry run keeps that text. It does not create, update, merge, or delete `customers` rows.

Mapped destinations that exist today are `customers.code`, `customers.name`, `customers.website`, `customers.country`, `customers.state`, `customers.city`, `customers.default_currency_code`, and the sales profile lookups for relationship status, account type, owner, and notes. Parent, LinkedIn, segment, category, and the capability columns have no destination column. Parent IDs are checked inside the workbook only.

A source-only dry run, with no existing customers and no configured lookups, reported 636 rows with no findings, 10 rows whose parent ID is not an `ACC-` ID, 31 domain overlaps, and no duplicate or missing account IDs. Lookup and owner warnings in that run reflect the empty comparison sets. The live `protrack.db` customer list was not opened.

The preparation screen is `/admin/sales-import`. A saved batch records the file hash and the report. `import_executed` stays false.
