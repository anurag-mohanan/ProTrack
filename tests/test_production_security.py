"""Production boot refuses insecure secrets, package installs, and the OIDC test login."""

from cryptography.fernet import Fernet

from app.core import crypto
from app.core.config import (
    DEV_DEFAULT_SECRET_KEY,
    assert_production_security,
    auto_install_dependencies_enabled,
    enforces_production_security,
)
from app.core.ensure_runtime_deps import ensure_critical_runtime_dependencies
from app.core.oidc import exchange_code, oidc_available, oidc_testing


def _production(monkeypatch):
    monkeypatch.setenv("PROTRACK_ENV", "production")
    monkeypatch.setenv("PROTRACK_STRICT_SECURITY", "false")
    monkeypatch.setenv("INTERNAL_RELEASE", "false")
    monkeypatch.setenv(
        "DATABASE_URL",
        "postgresql+psycopg2://protrack_app:not-printed@127.0.0.1:54329/protrack",
    )
    monkeypatch.delenv("PROTRACK_SECRET_KEY", raising=False)
    monkeypatch.delenv("PROTRACK_ENCRYPTION_KEY", raising=False)


def test_development_and_test_do_not_enforce_secrets(monkeypatch):
    monkeypatch.delenv("PROTRACK_SECRET_KEY", raising=False)
    monkeypatch.delenv("PROTRACK_ENCRYPTION_KEY", raising=False)
    for name in ("development", "test"):
        monkeypatch.setenv("PROTRACK_ENV", name)
        assert enforces_production_security() is False
        problems = assert_production_security()
        assert any("PROTRACK_SECRET_KEY" in item for item in problems)
        assert any("PROTRACK_ENCRYPTION_KEY" in item for item in problems)


def test_production_refuses_missing_secrets_without_echoing_them(monkeypatch):
    _production(monkeypatch)
    marker = "super-secret-marker-do-not-log"
    monkeypatch.setenv("PROTRACK_SECRET_KEY", marker)
    try:
        assert_production_security()
        raised = False
        message = ""
    except RuntimeError as exc:
        raised = True
        message = str(exc)
    assert raised
    assert "PROTRACK_ENCRYPTION_KEY" in message
    assert marker not in message
    assert DEV_DEFAULT_SECRET_KEY not in message


def test_production_refuses_missing_signing_key_and_the_dev_default(monkeypatch):
    _production(monkeypatch)
    monkeypatch.setenv("PROTRACK_ENCRYPTION_KEY", Fernet.generate_key().decode())
    try:
        assert_production_security()
        assert False, "missing signing key must stop startup"
    except RuntimeError as exc:
        assert "PROTRACK_SECRET_KEY" in str(exc)

    monkeypatch.setenv("PROTRACK_SECRET_KEY", DEV_DEFAULT_SECRET_KEY)
    try:
        assert_production_security()
        assert False, "development signing key must stop startup"
    except RuntimeError as exc:
        assert "PROTRACK_SECRET_KEY" in str(exc)
        assert DEV_DEFAULT_SECRET_KEY not in str(exc)


def test_valid_production_secrets_are_used_for_encryption(monkeypatch):
    _production(monkeypatch)
    secret = "production-signing-key-not-the-default"
    material = Fernet.generate_key().decode()
    monkeypatch.setenv("PROTRACK_SECRET_KEY", secret)
    monkeypatch.setenv("PROTRACK_ENCRYPTION_KEY", material)
    previous = crypto._fernet
    try:
        problems = assert_production_security()
        assert not any("PROTRACK_SECRET_KEY" in item or "PROTRACK_ENCRYPTION_KEY" in item for item in problems)
        token = crypto.encrypt("stored-smtp-password")
        assert crypto.decrypt(token) == "stored-smtp-password"
        assert Fernet(material.encode()).decrypt(token.encode()) == b"stored-smtp-password"
        assert secret not in token
        assert material not in token
    finally:
        crypto._fernet = previous


def test_staging_is_enforced_like_production(monkeypatch):
    monkeypatch.setenv("PROTRACK_ENV", "staging")
    monkeypatch.delenv("PROTRACK_SECRET_KEY", raising=False)
    monkeypatch.delenv("PROTRACK_ENCRYPTION_KEY", raising=False)
    assert enforces_production_security() is True
    try:
        assert_production_security()
        assert False, "staging must refuse missing secrets"
    except RuntimeError as exc:
        assert "PROTRACK_SECRET_KEY" in str(exc)


def test_production_refuses_release_bypass_and_non_application_database(monkeypatch):
    _production(monkeypatch)
    monkeypatch.setenv("PROTRACK_SECRET_KEY", "production-signing-key-not-the-default")
    monkeypatch.setenv("PROTRACK_ENCRYPTION_KEY", Fernet.generate_key().decode())
    monkeypatch.setenv("INTERNAL_RELEASE", "true")
    try:
        assert_production_security()
        assert False, "internal release must not boot in production"
    except RuntimeError as exc:
        assert "INTERNAL_RELEASE" in str(exc)

    monkeypatch.setenv("INTERNAL_RELEASE", "false")
    monkeypatch.setenv("DATABASE_URL", "sqlite:///./protrack.db")
    try:
        assert_production_security()
        assert False, "sqlite must not boot as production"
    except RuntimeError as exc:
        message = str(exc)
        assert "PostgreSQL" in message
        assert "protrack.db" not in message

    monkeypatch.setenv(
        "DATABASE_URL",
        "postgresql+psycopg2://protrack_migrator:not-printed@127.0.0.1:54329/protrack",
    )
    try:
        assert_production_security()
        assert False, "migration role must not boot the API"
    except RuntimeError as exc:
        message = str(exc)
        assert "application role" in message
        assert "not-printed" not in message
    _production(monkeypatch)
    monkeypatch.setenv("PROTRACK_AUTO_INSTALL_DEPS", "1")
    assert auto_install_dependencies_enabled() is False

    def _missing(_names):
        return ["pdfplumber"]

    def _pip_must_not_run(*_args, **_kwargs):
        raise AssertionError("startup invoked pip")

    monkeypatch.setattr("app.core.ensure_runtime_deps._missing_modules", _missing)
    monkeypatch.setattr("app.core.ensure_runtime_deps.subprocess.run", _pip_must_not_run)
    status = ensure_critical_runtime_dependencies(
        auto_install=auto_install_dependencies_enabled()
    )
    assert status["ok"] is False
    assert status["installed"] is False
    assert status["missing_before"] == ["pdfplumber"]


def test_development_can_still_auto_install(monkeypatch):
    monkeypatch.setenv("PROTRACK_ENV", "development")
    monkeypatch.delenv("PROTRACK_AUTO_INSTALL_DEPS", raising=False)
    assert auto_install_dependencies_enabled() is True
    monkeypatch.setenv("PROTRACK_AUTO_INSTALL_DEPS", "0")
    assert auto_install_dependencies_enabled() is False


def test_oidc_testing_endpoint_is_rejected_in_production(client, monkeypatch):
    monkeypatch.setenv("PROTRACK_ENV", "production")
    monkeypatch.setenv("OIDC_ENABLED", "true")
    monkeypatch.setenv("OIDC_TESTING", "true")
    assert oidc_testing() is False
    assert oidc_available() is False
    response = client.get(
        "/api/v1/auth/oidc/testing-authorize?state=test-state&email=admin@prosohm.com",
        follow_redirects=False,
    )
    assert response.status_code == 404
    assert "oidc-test:" not in response.text
    assert "access_token" not in response.text
    try:
        exchange_code("oidc-test:subject:admin@prosohm.com")
        assert False, "production must not exchange a fake OIDC code"
    except RuntimeError:
        pass


def test_oidc_testing_endpoint_stays_available_in_development(client, monkeypatch):
    monkeypatch.setenv("PROTRACK_ENV", "development")
    monkeypatch.setenv("OIDC_ENABLED", "true")
    monkeypatch.setenv("OIDC_TESTING", "true")
    assert oidc_testing() is True
    response = client.get(
        "/api/v1/auth/oidc/testing-authorize?state=test-state&email=admin@prosohm.com",
        follow_redirects=False,
    )
    assert response.status_code == 302
    assert "oidc-test" in response.headers["location"]
