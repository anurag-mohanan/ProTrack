"""Operational evidence and named approvals. No cutover is executed."""

from __future__ import annotations

from app.services.cutover_evidence import APPROVALS, REQUIREMENTS
from tests.conftest import IDS, login


def _item(payload: dict, code: str) -> dict:
    return next(row for row in payload["requirements"] if row["evidence_code"] == code)


def _approval(payload: dict, code: str) -> dict:
    return next(row for row in payload["approvals"] if row["approval_code"] == code)


def test_register_opens_unassigned_and_unverified(client):
    headers = login(client, "admin@prosohm.com")
    denied = client.get("/api/v1/cutover-review/evidence", headers=login(client, "binil@prosohm.com"))
    assert denied.status_code == 403

    opened = client.get("/api/v1/cutover-review/evidence", headers=headers)
    assert opened.status_code == 200
    body = opened.json()
    assert body["cutover_execution"] == "not_available"
    assert len(body["requirements"]) == len(REQUIREMENTS)
    assert len(body["approvals"]) == len(APPROVALS)
    assert body["collection"]["collection_status"] == "NOT_READY"
    assert body["collection"]["verified"] == 0
    assert body["collection"]["approvals_approved"] == 0
    assert body["collection"]["approvals_unassigned"] == len(APPROVALS)
    assert body["collection"]["unassigned"] == len(REQUIREMENTS)
    finance = _item(body, "EV-DAT-07")
    assert finance["status"] == "NOT_REQUESTED"
    assert "has not been migrated" in finance["description"]
    assert "No file migration has been performed" in _item(body, "EV-DAT-09")["description"]
    assert _approval(body, "AP-CUT")["status"] == "NOT_ASSIGNED"
    assert _approval(body, "AP-CUT")["approver_user_id"] is None


def test_evidence_and_approvals_require_a_different_person(client):
    admin = login(client, "admin@prosohm.com")
    owner = login(client, "binil@prosohm.com")

    assigned = client.post(
        "/api/v1/cutover-review/evidence/EV-DAT-07/assign",
        headers=admin,
        json={
            "user_id": str(IDS["user_binil"]),
            "reviewer_user_id": str(IDS["user_admin"]),
            "due_at": "2020-01-01T00:00:00Z",
            "notes": "Owner for the finance acknowledgement.",
        },
    )
    assert assigned.status_code == 200
    assert _item(assigned.json(), "EV-DAT-07")["assignment_status"] == "ASSIGNED"
    assert _item(assigned.json(), "EV-DAT-07")["owner_user_id"] == str(IDS["user_binil"])
    assert assigned.json()["collection"]["overdue"] >= 1

    reassigned = client.post(
        "/api/v1/cutover-review/evidence/EV-DAT-07/assign",
        headers=admin,
        json={"user_id": str(IDS["user_pm"]), "reviewer_user_id": str(IDS["user_admin"])},
    )
    assert reassigned.status_code == 200
    assert _item(reassigned.json(), "EV-DAT-07")["owner_user_id"] == str(IDS["user_pm"])
    restored = client.post(
        "/api/v1/cutover-review/evidence/EV-DAT-07/assign",
        headers=admin,
        json={"user_id": str(IDS["user_binil"]), "reviewer_user_id": str(IDS["user_admin"])},
    )
    assert restored.status_code == 200

    requested = client.post(
        "/api/v1/cutover-review/evidence/EV-DAT-07/request",
        headers=admin,
        json={"notes": "Please acknowledge that finance data was not migrated."},
    )
    assert requested.status_code == 200
    assert _item(requested.json(), "EV-DAT-07")["status"] == "REQUESTED"

    admin_submit = client.post(
        "/api/v1/cutover-review/evidence/EV-DAT-07/submit",
        headers=admin,
        json={
            "kind": "explanation",
            "description": "Finance data has not been migrated.",
            "reference": "phase12:finance-empty",
        },
    )
    assert admin_submit.status_code == 403

    submitted = client.post(
        "/api/v1/cutover-review/evidence/EV-DAT-07/submit",
        headers=owner,
        json={
            "kind": "explanation",
            "description": "Finance data has not been migrated.",
            "reference": "phase12:finance-empty",
        },
    )
    assert submitted.status_code == 200
    revised = client.post(
        "/api/v1/cutover-review/evidence/EV-DAT-07/submit",
        headers=owner,
        json={
            "kind": "explanation",
            "description": "Finance data has still not been migrated.",
            "reference": "phase12:finance-empty-v2",
        },
    )
    assert revised.status_code == 200

    current = client.get("/api/v1/cutover-review/evidence", headers=admin)
    versions = [
        row["version"]
        for row in current.json()["submissions"]
        if row["requirement_id"] == _item(current.json(), "EV-DAT-07")["id"]
    ]
    assert versions == [1, 2]
    assert current.json()["collection"]["submitted"] == 1
    assert current.json()["collection"]["collection_status"] == "EVIDENCE_COLLECTION_IN_PROGRESS"

    owner_review = client.post(
        "/api/v1/cutover-review/evidence/EV-DAT-07/review",
        headers=owner,
        json={"result": "VERIFIED", "comment": "The owner must not verify this."},
    )
    assert owner_review.status_code == 403

    insufficient = client.post(
        "/api/v1/cutover-review/evidence/EV-DAT-07/review",
        headers=admin,
        json={"result": "INSUFFICIENT", "comment": "Add the source table count to the note."},
    )
    assert insufficient.status_code == 200
    assert _item(insufficient.json(), "EV-DAT-07")["status"] == "IN_PROGRESS"
    assert _item(insufficient.json(), "EV-DAT-07")["verification_status"] == "INSUFFICIENT"

    client.post(
        "/api/v1/cutover-review/evidence/EV-DAT-07/submit",
        headers=owner,
        json={
            "kind": "structured_result",
            "description": "Finance transaction tables were empty and were not migrated.",
            "reference": "phase12:finance-empty-v3",
        },
    )
    verified = client.post(
        "/api/v1/cutover-review/evidence/EV-DAT-07/review",
        headers=admin,
        json={"result": "VERIFIED", "comment": "The acknowledgement matches the Phase 12 record."},
    )
    assert verified.status_code == 200
    assert _item(verified.json(), "EV-DAT-07")["status"] == "VERIFIED"
    assert _item(verified.json(), "EV-DAT-07")["verified_by"] == str(IDS["user_admin"])
    assert _item(verified.json(), "EV-DAT-07")["verified_version"] == 3

    rejected_owner = client.post(
        "/api/v1/cutover-review/evidence/EV-DAT-08/assign",
        headers=admin,
        json={"user_id": str(IDS["user_binil"]), "reviewer_user_id": str(IDS["user_admin"])},
    )
    assert rejected_owner.status_code == 200
    client.post(
        "/api/v1/cutover-review/evidence/EV-DAT-08/submit",
        headers=owner,
        json={
            "kind": "explanation",
            "description": "Ticket data has not been migrated.",
            "reference": "phase12:tickets-empty",
        },
    )
    rejected = client.post(
        "/api/v1/cutover-review/evidence/EV-DAT-08/review",
        headers=admin,
        json={"result": "REJECTED", "comment": "The note does not identify the template rows."},
    )
    assert rejected.status_code == 200
    assert _item(rejected.json(), "EV-DAT-08")["status"] == "REJECTED"

    not_applicable = client.post(
        "/api/v1/cutover-review/evidence/EV-SEC-01/review",
        headers=admin,
        json={"result": "NOT_APPLICABLE", "comment": "Critical evidence cannot be waived this way."},
    )
    assert not_applicable.status_code == 409
    waived = client.post(
        "/api/v1/cutover-review/evidence/EV-BKP-08/review",
        headers=admin,
        json={"result": "NOT_APPLICABLE", "comment": "No recovery point objective has been agreed."},
    )
    assert waived.status_code == 200
    assert _item(waived.json(), "EV-BKP-08")["status"] == "NOT_APPLICABLE"

    blocked = client.post(
        "/api/v1/cutover-review/evidence/EV-OPS-03/block",
        headers=admin,
        json={"reason": "The write freeze procedure has no named operator."},
    )
    assert blocked.status_code == 200
    assert blocked.json()["collection"]["collection_status"] == "BLOCKED"
    assert blocked.json()["collection"]["blocked"] == 1

    review = client.get("/api/v1/cutover-review", headers=admin)
    cp14 = next(row for row in review.json()["items"] if row["prerequisite_id"] == "CP-14")
    assert cp14["evidence_complete"] is True
    cp06 = next(row for row in review.json()["items"] if row["prerequisite_id"] == "CP-06")
    assert cp06["evidence_complete"] is False

    client.post(
        "/api/v1/cutover-review/assign",
        headers=admin,
        json={"user_id": str(IDS["user_admin"])},
    )
    client.post("/api/v1/cutover-review/status", headers=admin, json={"status": "IN_REVIEW"})
    recorded = client.post(
        "/api/v1/cutover-review/decision",
        headers=admin,
        json={"decision": "NO-GO", "rationale": "Evidence collection is still incomplete."},
    )
    assert recorded.status_code == 200
    assert recorded.json()["decisions"][0]["stale"] is False

    client.post(
        "/api/v1/cutover-review/evidence/EV-DAT-09/assign",
        headers=admin,
        json={"user_id": str(IDS["user_binil"]), "reviewer_user_id": str(IDS["user_admin"])},
    )
    client.post(
        "/api/v1/cutover-review/evidence/EV-DAT-09/submit",
        headers=owner,
        json={
            "kind": "explanation",
            "description": "No file migration has been performed.",
            "reference": "phase12:files-not-migrated",
        },
    )
    stale = client.get("/api/v1/cutover-review", headers=admin)
    assert stale.json()["decisions"][0]["stale"] is True
    assert any(row["action"] == "decision_invalidated" for row in stale.json()["audit"])
    go = client.post(
        "/api/v1/cutover-review/decision",
        headers=admin,
        json={"decision": "GO", "rationale": "This must stay unavailable."},
    )
    assert go.status_code == 409

    approver = client.post(
        "/api/v1/cutover-review/approvals/AP-TEC/assign",
        headers=admin,
        json={"user_id": str(IDS["user_binil"])},
    )
    assert approver.status_code == 200
    assert _approval(approver.json(), "AP-TEC")["status"] == "NOT_ASSIGNED"
    requested_approval = client.post(
        "/api/v1/cutover-review/approvals/AP-TEC/request",
        headers=admin,
        json={"comment": "Please decide the technical category."},
    )
    assert requested_approval.status_code == 200
    assert _approval(requested_approval.json(), "AP-TEC")["status"] == "PENDING"
    assert requested_approval.json()["collection"]["approvals_pending"] == 1

    outsider = client.post(
        "/api/v1/cutover-review/approvals/AP-TEC/decide",
        headers=admin,
        json={"decision": "APPROVED", "comment": "The requester cannot approve this."},
    )
    assert outsider.status_code == 403
    approved = client.post(
        "/api/v1/cutover-review/approvals/AP-TEC/decide",
        headers=owner,
        json={"decision": "APPROVED", "comment": "Technical evidence is still incomplete."},
    )
    assert approved.status_code == 200
    assert approved.json()["decision"] == "APPROVED"

    client.post(
        "/api/v1/cutover-review/approvals/AP-SEC/assign",
        headers=admin,
        json={"user_id": str(IDS["user_binil"])},
    )
    client.post("/api/v1/cutover-review/approvals/AP-SEC/request", headers=admin, json={})
    duplicate = client.post(
        "/api/v1/cutover-review/approvals/AP-SEC/decide",
        headers=owner,
        json={"decision": "APPROVED", "comment": "The same person cannot approve a second category."},
    )
    assert duplicate.status_code == 409

    self_request = client.post(
        "/api/v1/cutover-review/approvals/AP-BUS/assign",
        headers=admin,
        json={"user_id": str(IDS["user_admin"])},
    )
    assert self_request.status_code == 200
    same_person = client.post(
        "/api/v1/cutover-review/approvals/AP-BUS/request",
        headers=admin,
        json={},
    )
    assert same_person.status_code == 409

    client.post(
        "/api/v1/cutover-review/approvals/AP-OPS/assign",
        headers=admin,
        json={"user_id": str(IDS["user_binil"])},
    )
    client.post("/api/v1/cutover-review/approvals/AP-OPS/request", headers=admin, json={})
    withdrawn = client.post(
        "/api/v1/cutover-review/approvals/AP-OPS/decide",
        headers=admin,
        json={"decision": "WITHDRAWN", "comment": "Withdraw this request until operations evidence exists."},
    )
    assert withdrawn.status_code == 200
    assert _approval(withdrawn.json(), "AP-OPS")["status"] == "WITHDRAWN"
    deferred = client.post(
        "/api/v1/cutover-review/approvals/AP-SEC/decide",
        headers=owner,
        json={"decision": "DEFERRED", "comment": "Security approval waits for the missing sign-off."},
    )
    assert deferred.status_code == 200

    final = client.get("/api/v1/cutover-review/evidence", headers=admin)
    assert final.json()["collection"]["approvals_approved"] == 1
    assert final.json()["collection"]["approvals_deferred"] == 1
    assert final.json()["cutover_execution"] == "not_available"
    audit = client.get("/api/v1/cutover-review", headers=admin).json()["audit"]
    assert any(row["action"] == "owner_assigned" for row in audit)
    assert any(row["action"] == "evidence_verified" for row in audit)
    assert any(row["action"] == "approval_recorded" for row in audit)
