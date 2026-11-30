"""Human cutover-review workflow. No cutover is executed."""

from __future__ import annotations

from sqlalchemy import select

from app.models.cutover_review import CutoverReviewDecision
from tests.conftest import IDS, login


def test_non_admin_cannot_open_the_review(client):
    headers = login(client, "binil@prosohm.com")
    response = client.get("/api/v1/cutover-review", headers=headers)
    assert response.status_code == 403


def test_go_is_blocked_and_no_go_is_recorded_without_overwriting(client):
    headers = login(client, "admin@prosohm.com")
    opened = client.get("/api/v1/cutover-review", headers=headers)
    assert opened.status_code == 200
    body = opened.json()
    assert body["status"] == "NOT_ASSIGNED"
    assert body["reviewer"] is None
    assert body["go_allowed"] is False
    assert body["cutover_execution"] == "not_available"
    assert "CP-01" in body["blockers"]
    assert all(item["evidence_complete"] is False for item in body["items"])

    assigned = client.post(
        "/api/v1/cutover-review/assign",
        headers=headers,
        json={"user_id": str(IDS["user_admin"])},
    )
    assert assigned.status_code == 200
    assert assigned.json()["status"] == "ASSIGNED"
    assert assigned.json()["reviewer"]["id"] == str(IDS["user_admin"])

    refused = client.post(
        "/api/v1/cutover-review/assign",
        headers=headers,
        json={"user_id": str(IDS["user_binil"])},
    )
    assert refused.status_code == 404

    started = client.post(
        "/api/v1/cutover-review/status",
        headers=headers,
        json={"status": "IN_REVIEW"},
    )
    assert started.status_code == 200
    assert started.json()["status"] == "IN_REVIEW"

    skipped = client.post(
        "/api/v1/cutover-review/status",
        headers=headers,
        json={"status": "READY_FOR_DECISION"},
    )
    assert skipped.status_code == 409

    verified = client.post(
        "/api/v1/cutover-review/items/CP-01",
        headers=headers,
        json={"result": "VERIFIED", "comment": "document exists"},
    )
    assert verified.status_code == 409

    insufficient = client.post(
        "/api/v1/cutover-review/items/CP-01",
        headers=headers,
        json={"result": "INSUFFICIENT", "comment": "No signed authorization."},
    )
    assert insufficient.status_code == 200
    cp01 = next(item for item in insufficient.json()["items"] if item["prerequisite_id"] == "CP-01")
    assert cp01["review_result"] == "INSUFFICIENT"
    assert cp01["reviewed_by"] == str(IDS["user_admin"])

    go = client.post(
        "/api/v1/cutover-review/decision",
        headers=headers,
        json={"decision": "GO", "rationale": "This must not be accepted."},
    )
    assert go.status_code == 409

    recorded = client.post(
        "/api/v1/cutover-review/decision",
        headers=headers,
        json={
            "decision": "NO-GO",
            "rationale": "Critical prerequisites have no verified evidence.",
            "outstanding_risks": "Bind residual, empty finance and tickets, ineligible files.",
        },
    )
    assert recorded.status_code == 200
    assert recorded.json()["status"] == "DECISION_RECORDED"
    assert recorded.json()["decisions"][0]["decision"] == "NO-GO"
    assert recorded.json()["decisions"][0]["stale"] is False
    assert any(row["action"] == "decision_recorded" for row in recorded.json()["audit"])

    overwrite = client.post(
        "/api/v1/cutover-review/decision",
        headers=headers,
        json={"decision": "DEFERRED", "rationale": "Do not replace the recorded decision."},
    )
    assert overwrite.status_code == 409

    designer = login(client, "binil@prosohm.com")
    outsider = client.post(
        "/api/v1/cutover-review/decision",
        headers=designer,
        json={"decision": "REJECTED", "rationale": "A designer cannot decide."},
    )
    assert outsider.status_code == 403

    reopened = client.post(
        "/api/v1/cutover-review/reopen",
        headers=headers,
        json={"reason": "A new revision is required after the no-go."},
    )
    assert reopened.status_code == 200
    assert reopened.json()["revision"] == 2
    assert reopened.json()["status"] == "NOT_ASSIGNED"
    assert reopened.json()["decisions"] == []
    assert reopened.json()["history"][0]["decision"] == "NO-GO"

    assigned_again = client.post(
        "/api/v1/cutover-review/assign",
        headers=headers,
        json={"user_id": str(IDS["user_admin"])},
    )
    assert assigned_again.status_code == 200
    client.post("/api/v1/cutover-review/status", headers=headers, json={"status": "IN_REVIEW"})
    deferred = client.post(
        "/api/v1/cutover-review/decision",
        headers=headers,
        json={"decision": "DEFERRED", "rationale": "Wait for a named decision maker."},
    )
    assert deferred.status_code == 200
    assert deferred.json()["decisions"][0]["decision"] == "DEFERRED"

    client.post(
        "/api/v1/cutover-review/reopen",
        headers=headers,
        json={"reason": "Record a rejection on its own revision."},
    )
    client.post(
        "/api/v1/cutover-review/assign",
        headers=headers,
        json={"user_id": str(IDS["user_admin"])},
    )
    client.post("/api/v1/cutover-review/status", headers=headers, json={"status": "IN_REVIEW"})
    rejected = client.post(
        "/api/v1/cutover-review/decision",
        headers=headers,
        json={"decision": "REJECTED", "rationale": "Return the package for remediation."},
    )
    assert rejected.status_code == 200
    assert rejected.json()["decisions"][0]["decision"] == "REJECTED"
    assert [row["decision"] for row in rejected.json()["history"]] == ["NO-GO", "DEFERRED", "REJECTED"]


def test_a_changed_package_marks_the_recorded_decision_stale(client, session):
    headers = login(client, "admin@prosohm.com")
    client.post(
        "/api/v1/cutover-review/assign",
        headers=headers,
        json={"user_id": str(IDS["user_admin"])},
    )
    client.post("/api/v1/cutover-review/status", headers=headers, json={"status": "IN_REVIEW"})
    recorded = client.post(
        "/api/v1/cutover-review/decision",
        headers=headers,
        json={"decision": "NO-GO", "rationale": "Recorded against this package hash."},
    )
    assert recorded.status_code == 200
    decision = session.scalar(select(CutoverReviewDecision))
    assert decision is not None
    decision.package_hash = "0" * 64
    session.commit()
    refreshed = client.get("/api/v1/cutover-review", headers=headers)
    assert refreshed.status_code == 200
    assert refreshed.json()["decisions"][0]["stale"] is True
    assert any(row["action"] == "decision_invalidated" for row in refreshed.json()["audit"])
