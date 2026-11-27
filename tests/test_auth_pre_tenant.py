"""Unknown-user login must answer 401 and must not require a tenant."""

from app.db.tenant_filter import without_tenant_filter
from app.models.auth_event import AuthSecurityEvent


def test_unknown_login_is_401_and_stores_a_fingerprint(client, session):
    response = client.post(
        "/api/v1/auth/login",
        json={"email": "missing-phase4@example.com", "password": "not-the-password"},
    )
    assert response.status_code == 401
    assert "missing-phase4@example.com" not in response.text
    assert "not-the-password" not in response.text
    with without_tenant_filter():
        event = (
            session.query(AuthSecurityEvent)
            .filter(AuthSecurityEvent.reason_code == "user_not_found")
            .one()
        )
    assert "missing-phase4" not in event.email_fingerprint
    assert len(event.email_fingerprint) == 64
