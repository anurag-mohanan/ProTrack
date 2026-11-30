"""Prepare a sales workbook and decide whether an import may be authorized.

Parsing and classification do not write customers.
"""

from __future__ import annotations

import hashlib
import io
import re
from collections import Counter, defaultdict
from urllib.parse import urlparse

from openpyxl import load_workbook

MAPPING_VERSION = "sales-import-map-1"
ACCOUNT_SHEET = "Company Discovery"
ACCOUNT_ID_PATTERN = re.compile(r"^ACC-\d{6}$")
VERSION_PATTERN = re.compile(r"v(\d+)", re.IGNORECASE)
MAX_BYTES = 25_000_000

FIELD_MAPPINGS: tuple[tuple[str, str, str, str, str, str, str], ...] = (
    ("Account ID", "customers.code", "mapped", "string", "Trim outer whitespace only", "Must match ACC- and six digits", "Preserved exactly. Not converted to an integer."),
    ("Company Name", "customers.name", "mapped", "string", "Trim outer whitespace", "Required. Maximum 200 characters", "Name is not unique in the application."),
    ("Website", "customers.website", "mapped", "string", "Stored as written", "Maximum 255 characters. A domain is derived only for comparison", "The domain is not a customer column."),
    ("Country", "customers.country", "mapped", "string", "Trim", "Maximum 100 characters", ""),
    ("State / Province", "customers.state", "mapped", "string", "Trim", "Maximum 100 characters", ""),
    ("City", "customers.city", "mapped", "string", "Trim", "Maximum 100 characters", ""),
    ("Account Currency", "customers.default_currency_code", "mapped", "string", "Accepted only when it is three letters", "Otherwise left unmapped for that row", "The application default is INR."),
    ("Sales Team Account Notes / Restrictions", "customer_sales_profiles.notes", "mapped", "text", "Trim", "No length rewrite", "Customer notes are a different field and are not overwritten."),
    ("Relationship Status", "sales_relationship_statuses.name", "mapped", "lookup", "Match the configured name", "Unknown values stay on the row as a warning", "A missing lookup is not created."),
    ("Account Type", "sales_account_types.name", "mapped", "lookup", "Match the configured name", "Unknown values stay on the row as a warning", "A missing lookup is not created."),
    ("Account Owner", "customer_sales_profiles.owner_user_id", "mapped", "user", "Match an existing user's full name", "An unknown owner is a warning", "No user is created."),
    ("Parent Account ID", "", "unsupported", "string", "Validated inside the workbook only", "Must refer to an Account ID in this sheet", "customers has no parent column. No parent is inferred from a name."),
    ("Parent Account Name", "", "unsupported", "string", "Compared with the referenced account", "A different name is a warning", "The name is not used to choose a parent."),
    ("LinkedIn Company URL", "", "unmapped", "string", "", "", "No LinkedIn column on the customer."),
    ("Primary Segment", "", "unmapped", "string", "", "", "No sales segment column."),
    ("Business Category", "", "unmapped", "string", "", "", "No industry column."),
    ("Account Status", "", "unmapped", "string", "", "", "Customer active flag is not set from this value."),
    ("Suggested Relevance", "", "unmapped", "string", "", "", ""),
    ("Assessment", "", "unmapped", "string", "", "", ""),
    ("Verification Status", "", "unmapped", "string", "", "", ""),
    ("Reconciliation Status", "", "unmapped", "string", "", "", ""),
)


def mapping_report() -> list[dict[str, str]]:
    return [
        {
            "source_field": source,
            "destination_field": destination,
            "mapping_status": status,
            "data_type": data_type,
            "transformation": transformation,
            "validation_rule": rule,
            "notes": notes,
        }
        for source, destination, status, data_type, transformation, rule, notes in FIELD_MAPPINGS
    ]


def _cell(value: object) -> str:
    if value is None:
        return ""
    if isinstance(value, bool):
        return "TRUE" if value else "FALSE"
    if isinstance(value, float) and value.is_integer():
        return str(int(value))
    return str(value).strip()


def _domain(website: str) -> str:
    text = website.strip()
    if not text:
        return ""
    candidate = text if "://" in text else f"https://{text}"
    host = (urlparse(candidate).hostname or "").lower()
    if host.startswith("www."):
        host = host[4:]
    return host


def _normalize_name(name: str) -> str:
    text = name.lower().replace("&", " and ")
    text = re.sub(r"[^a-z0-9]+", " ", text)
    return re.sub(r"\s+", " ", text).strip()


def _version(filename: str) -> str:
    match = VERSION_PATTERN.search(filename)
    return f"v{match.group(1)}" if match else "unversioned"


def _load(content: bytes):
    try:
        return load_workbook(io.BytesIO(content), read_only=True, data_only=True)
    except Exception as exc:
        raise ValueError("The file is not a readable Excel workbook.") from exc


def gate_decision(report: dict) -> dict:
    """Classify the prepared report before any customer write."""
    blockers: list[str] = []
    integrity = report["id_integrity"]
    if report["source"]["structure_errors"]:
        blockers.append("The worksheet has repeated headers.")
    if integrity["duplicate_ids"]:
        blockers.append("The workbook contains duplicate Account IDs.")
    if integrity["missing_ids"]:
        blockers.append("The workbook contains missing Account IDs.")
    if integrity["invalid_ids"]:
        blockers.append("The workbook contains invalid Account IDs.")
    if report["relationships"]["circular_references"]:
        blockers.append("The workbook contains circular parent references.")
    identity_conflicts = [
        row["account_id"]
        for row in report["records"]
        if any("different name" in warning for warning in row["warnings"])
    ]
    if identity_conflicts:
        blockers.append("An Account ID already exists with a different company name.")
    inserts = review = rejected = skips = 0
    for row in report["records"]:
        if row["classification"] == "INVALID RECORD":
            rejected += 1
        elif row["classification"] == "NEW RECORD":
            inserts += 1
        elif row["classification"] == "EXISTING RECORD" and not any(
            item.get("recommended_action") == "REVIEW" for item in row["collisions"]
        ):
            skips += 1
        else:
            review += 1
    if blockers:
        decision = "BLOCKED"
    elif rejected or review:
        decision = "REQUIRES MANUAL REVIEW"
    else:
        decision = "READY TO IMPORT"
    return {
        "decision": decision,
        "blockers": blockers,
        "scope": None if decision == "BLOCKED" else "new-records-only",
        "eligible_inserts": inserts,
        "existing_skipped": skips,
        "rejected": rejected,
        "review": review,
        "identity_conflicts": identity_conflicts,
        "parents_imported": False,
    }


def prepare_workbook(
    content: bytes,
    filename: str,
    *,
    worksheet: str | None,
    existing_accounts: list[dict[str, str]],
    account_types: set[str],
    relationship_statuses: set[str],
    owner_names: set[str] | list[str],
) -> dict:
    if len(content) > MAX_BYTES:
        raise ValueError("The workbook is larger than 25 MB.")
    if not filename.lower().endswith(".xlsx"):
        raise ValueError("Only an .xlsx workbook can be prepared.")
    file_hash = hashlib.sha256(content).hexdigest()
    workbook = _load(content)
    try:
        sheet_names = list(workbook.sheetnames)
        sheet_name = worksheet or ACCOUNT_SHEET
        if sheet_name not in sheet_names:
            raise ValueError(f"Worksheet {sheet_name} was not found. Sheets: {', '.join(sheet_names)}")
        rows = list(workbook[sheet_name].iter_rows(values_only=True))
    finally:
        workbook.close()
    if not rows:
        raise ValueError("The worksheet has no header row.")
    headers = [_cell(cell) for cell in rows[0]]
    header_index = {name: index for index, name in enumerate(headers) if name}
    if "Account ID" not in header_index or "Company Name" not in header_index:
        raise ValueError("The worksheet does not have Account ID and Company Name headers.")
    repeated = sorted({name for name in headers if name and headers.count(name) > 1})
    known_sources = {item[0] for item in FIELD_MAPPINGS}
    unexpected = sorted(
        name for name in header_index if name not in known_sources and not _capability(name)
    )

    def value(row: tuple, header: str) -> str:
        index = header_index.get(header)
        if index is None or index >= len(row):
            return ""
        return _cell(row[index])

    parsed: list[dict] = []
    empty_rows = 0
    for offset, row in enumerate(rows[1:], start=2):
        if row is None or all(cell is None or _cell(cell) == "" for cell in row):
            empty_rows += 1
            continue
        raw_id = row[header_index["Account ID"]] if header_index["Account ID"] < len(row) else None
        account_id = value(row, "Account ID")
        website = value(row, "Website")
        parsed.append(
            {
                "row_number": offset,
                "account_id": account_id,
                "raw_id_type": type(raw_id).__name__ if raw_id is not None and raw_id != "" else "empty",
                "company_name": value(row, "Company Name"),
                "website": website,
                "domain": _domain(website),
                "country": value(row, "Country"),
                "state": value(row, "State / Province"),
                "city": value(row, "City"),
                "currency": value(row, "Account Currency"),
                "relationship_status": value(row, "Relationship Status"),
                "account_type": value(row, "Account Type"),
                "owner": value(row, "Account Owner"),
                "parent_id": value(row, "Parent Account ID"),
                "parent_name": value(row, "Parent Account Name"),
                "notes": value(row, "Sales Team Account Notes / Restrictions"),
            }
        )

    id_rows: dict[str, list[int]] = defaultdict(list)
    names: dict[str, list[str]] = defaultdict(list)
    normalized: dict[str, list[str]] = defaultdict(list)
    domains: dict[str, list[str]] = defaultdict(list)
    for item in parsed:
        if item["account_id"]:
            id_rows[item["account_id"]].append(item["row_number"])
        if item["company_name"]:
            names[item["company_name"].casefold()].append(item["account_id"])
            normalized[_normalize_name(item["company_name"])].append(item["account_id"])
        if item["domain"]:
            domains[item["domain"]].append(item["account_id"])

    existing_by_code = {row["code"]: row for row in existing_accounts if row.get("code")}
    existing_names: dict[str, list[dict]] = defaultdict(list)
    existing_domains: dict[str, list[dict]] = defaultdict(list)
    for row in existing_accounts:
        if row.get("name"):
            existing_names[_normalize_name(row["name"])].append(row)
        domain = _domain(row.get("website") or "")
        if domain:
            existing_domains[domain].append(row)
    parent_of = {item["account_id"]: item["parent_id"] for item in parsed if item["account_id"]}
    by_id = {item["account_id"]: item for item in parsed if item["account_id"]}
    cycles = _cycles(parent_of)
    owner_counts = Counter(name.casefold() for name in owner_names if name)
    results = [
        _classify(
            item, id_rows, names, normalized, domains, existing_by_code, existing_names,
            existing_domains, parent_of, by_id, cycles, account_types, relationship_statuses, owner_counts,
        )
        for item in parsed
    ]

    valid_parents = 0
    invalid_parents = 0
    for item in parsed:
        if not item["parent_id"]:
            continue
        issues = _parent_issues(item, parent_of, by_id, cycles)
        if issues["errors"]:
            invalid_parents += 1
        else:
            valid_parents += 1
    summary = {
        "source_records": len(parsed),
        "empty_rows": empty_rows,
        "valid_records": sum(1 for row in results if row["validation_status"] == "VALID"),
        "invalid_records": sum(1 for row in results if row["validation_status"] == "ERROR"),
        "warnings": sum(1 for row in results if row["warnings"]),
        "new_record_candidates": sum(1 for row in results if row["classification"] == "NEW RECORD"),
        "existing_record_matches": sum(1 for row in results if row["classification"] == "EXISTING RECORD"),
        "duplicate_candidates": sum(1 for row in results if row["classification"] == "POTENTIAL DUPLICATE"),
        "records_requiring_review": sum(1 for row in results if row["warnings"] or row["collisions"] or row["classification"] == "INVALID RECORD"),
    }
    report = {
        "pre_import": True,
        "live_write": False,
        "source": {
            "filename": filename,
            "sha256": file_hash,
            "version": _version(filename),
            "worksheet": sheet_name,
            "worksheets": sheet_names,
            "row_count_including_header": len(rows),
            "header_count": len([name for name in headers if name]),
            "structure_errors": [f"Header {name} is repeated." for name in repeated],
            "unexpected_headers": unexpected,
        },
        "summary": summary,
        "id_integrity": {
            "total_ids": len(parsed),
            "unique_ids": len(id_rows),
            "duplicate_ids": sorted(account_id for account_id, found in id_rows.items() if len(found) > 1),
            "missing_ids": sum(1 for row in results if any(error == "Account ID is missing." for error in row["errors"])),
            "invalid_ids": [
                row["account_id"]
                for row in results
                if any(error.startswith("Account ID") for error in row["errors"])
            ],
            "collision_ids": sorted({row["account_id"] for row in results if row["collisions"] and row["account_id"]}),
        },
        "mapping": mapping_report(),
        "relationships": {
            "valid_parent_references": valid_parents,
            "invalid_parent_references": invalid_parents,
            "circular_references": sorted(cycles),
            "relationship_warnings": sum(1 for row in results if any(warning.startswith("Parent") for warning in row["warnings"])),
        },
        "records": results,
        "mapping_version": MAPPING_VERSION,
        "mapped_field_count": sum(1 for item in FIELD_MAPPINGS if item[2] == "mapped"),
        "unmapped_field_count": sum(1 for item in FIELD_MAPPINGS if item[2] != "mapped"),
    }
    report["gate"] = gate_decision(report)
    return report


def _capability(name: str) -> bool:
    return "–" in name or name.startswith(("IM ", "CM ", "TM ", "BM ", "PM ", "PD ", "TD ", "LD ", "DD ", "CD ", "AF ", "JF ", "ED ", "EN ", "DF ", "OT "))


def _classify(item, id_rows, names, normalized, domains, existing_by_code, existing_names, existing_domains, parent_of, by_id, cycles, account_types, relationship_statuses, owner_counts) -> dict:
    errors: list[str] = []
    warnings: list[str] = []
    info: list[str] = []
    collisions: list[dict] = []
    account_id = item["account_id"]
    if item["raw_id_type"] in {"int", "float"}:
        errors.append("Account ID was numeric, so leading zeros cannot be recovered. The cell must stay text.")
    if not account_id:
        errors.append("Account ID is missing.")
    elif not ACCOUNT_ID_PATTERN.fullmatch(account_id):
        errors.append("Account ID must stay in the form ACC-000000. It was not renumbered.")
    elif len(id_rows[account_id]) > 1:
        errors.append("Account ID is duplicated in the workbook.")
    if not item["company_name"]:
        errors.append("Company name is missing.")
    elif len(item["company_name"]) > 200:
        errors.append("Company name is longer than the customer name column.")
    for field, limit in (("country", 100), ("state", 100), ("city", 100), ("website", 255)):
        if len(item[field]) > limit:
            errors.append(f"{field} is longer than the destination column.")
    if item["website"] and not item["website"].lower().startswith(("http://", "https://")):
        warnings.append("Website does not start with http:// or https://. It was not rewritten.")
    if item["currency"] and not re.fullmatch(r"[A-Za-z]{3}", item["currency"]):
        warnings.append("Account currency is not a three-letter code, so it would not be written.")
    if item["relationship_status"] and item["relationship_status"].casefold() not in relationship_statuses:
        warnings.append("Relationship status is not a configured sales lookup.")
    if item["account_type"] and item["account_type"].casefold() not in account_types:
        warnings.append("Account type is not a configured sales lookup.")
    if item["owner"] and owner_counts[item["owner"].casefold()] == 0:
        warnings.append("Account owner does not match an existing user.")
    elif item["owner"] and owner_counts[item["owner"].casefold()] > 1:
        warnings.append("Account owner matches more than one user.")
    if item["company_name"] and len(names[item["company_name"].casefold()]) > 1:
        warnings.append("Another workbook row uses the same company name.")
    norm = _normalize_name(item["company_name"])
    if norm and len(set(normalized[norm])) > 1:
        info.append("Another workbook row normalizes to the same company name.")
    if item["domain"] and len(set(domains[item["domain"]])) > 1:
        warnings.append("Another workbook row uses the same website domain.")
    parent = _parent_issues(item, parent_of, by_id, cycles)
    errors.extend(parent["errors"])
    warnings.extend(parent["warnings"])
    if account_id and account_id in existing_by_code:
        current = existing_by_code[account_id]
        same_name = _normalize_name(current.get("name") or "") == norm
        collisions.append(_collision(account_id, account_id, item, current, "existing-account-id", 1.0 if same_name else 0.6, "customers.code already uses this Account ID.", "IGNORE_COLLISION" if same_name else "REVIEW"))
        if not same_name:
            warnings.append("This Account ID already exists on a customer with a different name.")
    else:
        for current in existing_names.get(norm, []):
            collisions.append(_collision(account_id, current.get("code") or "", item, current, "existing-normalized-name", 0.75, "The normalized company name matches an existing customer.", "REVIEW"))
        if item["domain"]:
            for current in existing_domains.get(item["domain"], []):
                collisions.append(_collision(account_id, current.get("code") or "", item, current, "existing-domain", 0.8, "The website domain matches an existing customer.", "REVIEW"))
    for other in dict.fromkeys(normalized.get(norm, [])):
        if other and other != account_id:
            collisions.append(_collision(account_id, other, item, by_id.get(other, {}), "source-normalized-name", 0.7, "Both Account IDs are in the workbook. Neither record is removed.", "REVIEW"))
            break
    for other in dict.fromkeys(domains.get(item["domain"], [])):
        if item["domain"] and other != account_id:
            collisions.append(_collision(account_id, other, item, by_id.get(other, {}), "source-domain", 0.8, "Both Account IDs share a domain. Neither record is removed.", "KEEP_BOTH"))
            break
    if errors:
        classification = "INVALID RECORD"
        outcome = "Blocked until the source row is corrected."
    elif any(row["collision_type"] == "existing-account-id" for row in collisions):
        classification = "EXISTING RECORD"
        outcome = "Candidate to review against the existing customer. No update is applied."
    elif collisions:
        classification = "POTENTIAL DUPLICATE"
        outcome = "Held for review. No merge is applied."
    elif warnings:
        classification = "WARNING"
        outcome = "Can be reviewed. No record is written."
    else:
        classification = "NEW RECORD"
        outcome = "Candidate to create later, using this Account ID."
    return {
        "row_number": item["row_number"],
        "account_id": account_id,
        "company_name": item["company_name"],
        "website": item["website"],
        "country": item["country"],
        "state": item["state"],
        "city": item["city"],
        "currency": item["currency"],
        "notes": item["notes"],
        "relationship_status": item["relationship_status"],
        "account_type": item["account_type"],
        "owner": item["owner"],
        "parent_account_id": item["parent_id"],
        "parent_name": item["parent_name"],
        "classification": classification,
        "validation_status": "ERROR" if errors else "WARNING" if warnings else "VALID",
        "errors": errors,
        "warnings": warnings,
        "information": info,
        "collisions": collisions,
        "proposed_outcome": outcome,
    }


def _collision(source_id, other_id, item, other, kind, confidence, evidence, action) -> dict:
    other_name = other.get("company_name") or other.get("name") or ""
    other_site = other.get("website") or ""
    return {
        "source_account_id": source_id,
        "existing_account_id": other_id,
        "company_names": [item["company_name"], other_name],
        "websites": [item["website"], other_site],
        "collision_type": kind,
        "confidence": confidence,
        "evidence": evidence,
        "recommended_action": action,
        "review_status": "OPEN",
    }


def _parent_issues(item, parent_of, by_id, cycles) -> dict[str, list[str]]:
    errors: list[str] = []
    warnings: list[str] = []
    parent = item["parent_id"]
    account_id = item["account_id"]
    if not parent:
        return {"errors": errors, "warnings": warnings}
    if not ACCOUNT_ID_PATTERN.fullmatch(parent):
        errors.append("Parent Account ID is not in the form ACC-000000.")
    elif parent == account_id:
        errors.append("The account is its own parent.")
    elif parent not in parent_of:
        errors.append("Parent Account ID is not in this workbook.")
    elif account_id in cycles:
        errors.append("The parent relationship is circular.")
    else:
        referenced = by_id.get(parent)
        if referenced and item["parent_name"] and _normalize_name(item["parent_name"]) != _normalize_name(referenced["company_name"]):
            warnings.append("Parent Account Name does not match the referenced company. The parent was not changed.")
    return {"errors": errors, "warnings": warnings}


def _cycles(parent_of: dict[str, str]) -> set[str]:
    cyclic: set[str] = set()
    for start in parent_of:
        seen: list[str] = []
        current = start
        while current and parent_of.get(current):
            if current in seen:
                cyclic.update(seen[seen.index(current):])
                break
            seen.append(current)
            current = parent_of[current]
    return cyclic
