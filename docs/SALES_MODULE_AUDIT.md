# Sales module audit (Phase A)

Date: 26 November 2026. Scope: repository inspection only. No Sales schema, import or screen was added.

RFQ and quotation workflows are out of scope. Zoho remains the operational system for those. This audit found no Zoho CRM, RFQ or quote API in ProTrack.

## 1. Existing account and customer data

The authoritative company record is `Customer` in `app/models/models.py` (`customers`).

- Primary key is a UUID. It is already the stable account id used by projects, contacts, quotes and timesheet entries. It must not be regenerated.
- Human code is optional, unique per tenant (`uq_customers_tenant_code`). Name is required and is **not** unique.
- Fields already present: name, code, address, notes, active flag, country, state, city, website, tax registration number, default currency, payment terms, payment model, default project template, team, project type, working model, folder structure, project-number format and sequence.
- There is no trading name, legal name, LinkedIn URL, industry, parent company, account type, relationship status, owner, priority, research status or capability profile.
- Customer import (`app/services/history_import_service.py`, pack `customers`) matches on **code only**. A matching code overwrites the name. A new code creates a new customer even if the name already exists. Rows without both code and name are skipped.

`Project.end_customer_id` is a second customer foreign key on a project (the end customer of a tool), not an account hierarchy.

## 2. Research sources and datasets located

Searched the ProTrack repository, `Documents`, and `Downloads` for the named research sets: Discover Press Tooling Companies, Research Company Links, Research Similar Tooling Companies, Prosohm Global Sales Database, discovery batches, research masters, source-link files, duplicate-review files.

**None of those datasets are in the repository or in those folders.** The only “sales” spreadsheets under Documents are unrelated Excel templates and an AdventureWorks sample. They must not be imported.

Consequence: Increment 2 cannot run until a designated research file is supplied and inspected. An earlier or sample file must not be treated as the latest master.

There is no research table, source-URL table, duplicate-review table or discovery batch in the application.

## 3. Customer to project

`Project.customer_id` is required. `Project.customer_contact_id` is optional. `Project.end_customer_id` is optional and points at another `Customer`. Tool number and project code are unique per tenant. Projects also carry team, stream (business line), project type and optional workstream links. Those classifications are for engineering delivery, not sales account type.

## 4. Customer to finance

`Quote.customer_id` is required. A quote may also point at `project_id` and `tool_number`. Commercial value lives on `QuoteRevision` (quoted revenue, hours, margin, locked FX rate and INR base amounts). Invoices are `QuoteInvoiceLine`. Collections are `QuotePaymentLine`, allocated FIFO. This is the only invoice and payment master. Sales must read it and must not copy it.

## 5. Existing revenue calculations

`app/services/management/business.py` is the account-level financial rollup already in the product. It states the rules and they should stay the single source:

- Invoiced revenue: invoice-line date, INR at the quote’s locked revision rate (`fy_turnover_service.quote_ledger_inr`).
- Collected cash: payment-line date.
- Outstanding: invoiced minus paid.
- Awarded value: active quote revision value, which is **not** invoiced revenue and **not** cash.
- No separate revenue-recognition rule.

Financial year is company settings, default April, via `app/services/finance/fy_calendar_service.py`. April–March is already the definition. Sales must call that service.

Opportunity value does not exist. It must never be added into invoiced, collected or awarded totals.

Finance figures are withheld without Finance view access (`FINANCE_DENIED` in the management service).

`plan_sales_from_quotes_service.py` builds a finance annual plan from awarded quotes. It is not a CRM and is not a place to store prospects.

## 6. Existing account-related functionality

Customers are an admin master: create, edit, contacts, commercial defaults, project-numbering defaults. The management cockpit already shows customer business performance from the finance ledger. There is no sales workspace, pipeline, research queue or account owner.

## 7. Contacts

`Contact` belongs to exactly one customer (cascade delete). Fields: first name, last name, email, phone, job title, primary flag, active flag, optional `contact_type_id`. `ContactType` is a configurable lookup. There is no many-account contact, LinkedIn, verification, source, relationship owner or buying-role evidence. A contact role must not be inferred.

## 8. Permissions

Access is role modules plus special permissions (`app/core/access_control.py`), enforced on the API. There is no Sales module.

`Director of Sales` exists as an executive role: company-wide visibility and approvals, not a sales-operations permission set. Engineering roles do not get a sales workspace. Finance-sensitive screens use the financial-planning module and finance specials. A future Sales module must be a new module key with view/create/edit/export/configure actions, and revenue/receivables must keep the existing finance checks.

## 9. Data inconsistencies

- Customer name is not unique; import identity is the code.
- An entry can carry a customer id that differs from its project’s customer. The customer timesheet pack now excludes that conflict from both packs. The underlying timesheet row is left as stored.
- `Project.actual_hours` is a cache of approved timesheet hours. It can drift from the live sum until `recalculate_project` runs. Finance invoicing does not use that cache.
- Held projects are an engineering status, not a sales status.

Production `protrack.db` was not opened. Duplicate names and orphan codes in live data were not counted.

## 10. Duplicate records

No duplicate-review store and no name/domain match. The customer import will create a second customer when the code differs. Any research load that inserts customers by name would create the parallel master this brief forbids.

## 11. Parent-company structures

None. No parent, subsidiary, site or facility table. `end_customer_id` must not be reused as a parent pointer: it means “who the tool is ultimately for” on one project.

## 12. Zoho

Zoho in this repository is mail only: SMTP host `smtp.zoho.com`, provider type `zoho`, and an admin action that applies those defaults. A test seeds a software row named Zoho Mail. There is no Zoho CRM, RFQ or quote integration to extend. None will be added in this module.

## 13. Other platform pieces Sales should reuse

- Users, teams and the existing RBAC. Audit log is `Activity` (`activities`): system events with native-enum action and entity type. It is the audit trail, not a sales call log. New sales activities need their own table. The account timeline can read audit rows; it should not write calls into `activities`.
- Notifications exist, with a fixed enum. New types need a schema sync. Until then, an existing type such as `workflow_automation` can carry a message, which is a poor long-term fit.
- Files: `DocumentAsset` (`document_assets`) is a generic entity-type plus entity-id store. Sales attachments should use it.
- Schema changes today are additive startup syncs under `app/db/phase*_schema_sync.py`. Alembic has a single baseline. New tables should follow the additive sync and must not rewrite customer, project or quote ids.
- UI: React routes in `App.tsx`, module gates, MUI workspace pages with tabs (the project workspace is the pattern).

## 14. Recommended architecture

Keep `customers.id` as the only commercial account id.

Add a 1:1 sales profile keyed by that id (not a second company table) for type, relationship status, owner, priority, LinkedIn, industry and notes. Account type, relationship status and research status are three different lookups.

Add research rows that are **not** customers until a person links or promotes them. A research row stores the original name, source URL, evidence, classification, researcher and status. Match suggestions use normalised name, domain, LinkedIn and an existing customer code or UUID. Ambiguous matches stay in duplicate review. No automatic merge.

Add opportunities as potential business: customer id, stage, estimated value and currency, probability, next action. No quote revision, submission or approval. Optional free-text external reference (for example a Zoho number) is a label, not a workflow.

Add sales activities linked to account, contact and opportunity. Do not overload the audit `Activity` table.

Revenue screens call `load_ledgers` / `quote_ledger_inr`. They label estimated pipeline, weighted pipeline, awarded revision value, invoiced and collected as separate numbers. Awarded value is shown only when a finance quote exists, and is described as the finance revision, not as the opportunity estimate.

When a parent link is added later, invoiced totals stay on the quote’s `customer_id`. A parent page lists children and their own totals. It does not add a child’s invoices to the parent and also leave them on the child.

## 15. Incremental plan

| Phase | Work | Blocker |
|---|---|---|
| A | This audit | Done |
| B | 1:1 sales profile and configurable type/status lookups on the existing customer. No new company id. | None, after this audit is accepted |
| C | Research table, match suggestions, duplicate review, promote/link. | The research file is not in the repo. Do not import a substitute. |
| D | Account workspace tabs and capability rows with evidence. Extend contacts; do not replace them. | B |
| E | Sales activities and follow-up queues. | B |
| F | Opportunities and pipeline. No RFQ or quote screens. | B |
| G | Account revenue by calling the finance ledger. Permission-gated. | B, and finance view permission |
| H | Sales dashboard and reports that use the same queries as G and F. | F and G |
| I | Sales module permissions, configuration screens, regression tests. | With each phase, not after the fact |
| J | AI suggestions only after the tables above hold real data. | Not in the first build |

## 16. Risks

- Importing research as customers will split one company across two ids and split its projects and invoices.
- Summing parent and subsidiary invoices double-counts if the same quote is also stored on the parent.
- Showing opportunity value next to invoiced revenue without a label will be read as awarded business.
- Putting sales calls in the audit `Activity` enum forces a native-enum migration and mixes system audit with CRM notes.
- Building RFQ or quote editing would fork Zoho and the existing finance quote, which this scope forbids.
