import os
from pathlib import Path


def _flag(name: str, default: str = "") -> bool:
    return os.getenv(name, default).strip().lower() in ("1", "true", "yes", "on")


def _int(name: str, default: int) -> int:
    raw = os.getenv(name, "").strip()
    if not raw:
        return default
    try:
        return int(raw)
    except ValueError:
        return default


# --- Deployment environment -------------------------------------------------
# PROTRACK_ENV: "development" (default), "test", or "production".
# Development and test keep local defaults. Every other environment, including
# production and staging, must have real secrets and must not install packages
# or expose the OIDC test login during startup.
_RELAXED_ENVIRONMENTS = {"development", "dev", "local", "test", "testing"}
ENVIRONMENT = os.getenv("PROTRACK_ENV", "development").strip().lower() or "development"
IS_PRODUCTION = ENVIRONMENT in ("production", "prod")
# Retained for compatibility. Startup no longer consults it: non-development
# environments always refuse insecure secrets.
STRICT_SECURITY = _flag("PROTRACK_STRICT_SECURITY", "false")


def runtime_environment() -> str:
    """Environment name as set for this process, defaulting to development."""
    return os.getenv("PROTRACK_ENV", "development").strip().lower() or "development"


def enforces_production_security(environment: str | None = None) -> bool:
    """True when missing secrets, auto-install, and test login must be refused."""
    name = runtime_environment() if environment is None else environment.strip().lower()
    return name not in _RELAXED_ENVIRONMENTS


def auto_install_dependencies_enabled() -> bool:
    """Install missing packages only for a local developer process.

    Production, staging, and any other enforced environment never install
    during startup. ``PROTRACK_AUTO_INSTALL_DEPS=0`` also disables it in
    development.
    """
    if enforces_production_security():
        return False
    return os.getenv("PROTRACK_AUTO_INSTALL_DEPS", "1").strip().lower() not in {
        "0",
        "false",
        "no",
        "off",
    }

# --- Signing / encryption secrets -------------------------------------------
DEV_DEFAULT_SECRET_KEY = "dev-only-change-me-in-production"
SECRET_KEY = os.getenv("PROTRACK_SECRET_KEY", DEV_DEFAULT_SECRET_KEY)
ALGORITHM = "HS256"
ACCESS_TOKEN_EXPIRE_MINUTES = _int("PROTRACK_ACCESS_TOKEN_EXPIRE_MINUTES", 480)

# Fernet key (urlsafe base64, 32 bytes) used for symmetric encryption of stored
# secrets (e.g. SMTP passwords). When unset in development we derive a stable key
# from SECRET_KEY so the app keeps working; production must set a real key.
ENCRYPTION_KEY = os.getenv("PROTRACK_ENCRYPTION_KEY", "").strip()

APP_VERSION = os.getenv("PROTRACK_APP_VERSION", "1.0.0")
RELEASE_CANDIDATE = os.getenv("PROTRACK_RELEASE_CANDIDATE", "RC5")

FRONTEND_URL = os.getenv("PROTRACK_FRONTEND_URL", "https://protrack.prosohm.com")
API_PUBLIC_URL = os.getenv("PROTRACK_API_URL", "https://api.protrack.prosohm.com")

_default_cors = ",".join(
    [
        "http://localhost:5173",
        "http://127.0.0.1:5173",
        FRONTEND_URL,
    ]
)
CORS_ORIGINS = [
    origin.strip()
    for origin in os.getenv("PROTRACK_CORS_ORIGINS", _default_cors).split(",")
    if origin.strip()
]

# --- Transport / edge hardening ---------------------------------------------
# HSTS should only be enabled when the app is genuinely served over HTTPS.
ENABLE_HSTS = _flag("PROTRACK_ENABLE_HSTS", "true" if IS_PRODUCTION else "false")
# Comma-separated Host allowlist for TrustedHostMiddleware; empty disables it.
TRUSTED_HOSTS = [
    host.strip()
    for host in os.getenv("PROTRACK_TRUSTED_HOSTS", "").split(",")
    if host.strip()
]
# Hard cap on request body size (bytes) to blunt memory-exhaustion DoS.
MAX_REQUEST_BODY_BYTES = _int("PROTRACK_MAX_REQUEST_BODY_BYTES", 50 * 1024 * 1024)
# Per-file upload cap for import/attachment endpoints (bytes).
MAX_UPLOAD_BYTES = _int("PROTRACK_MAX_UPLOAD_BYTES", 25 * 1024 * 1024)

# --- Rate limiting ----------------------------------------------------------
RATE_LIMIT_ENABLED = _flag("PROTRACK_RATE_LIMIT_ENABLED", "true")
# Applied to authentication endpoints (login / token / change-password).
AUTH_RATE_LIMIT = os.getenv("PROTRACK_AUTH_RATE_LIMIT", "10/minute")

# --- Authentication policy defaults -----------------------------------------
# These are defaults; the effective values can be overridden at runtime via the
# security policy settings store (see governance workstream).
LOCKOUT_MAX_FAILED_ATTEMPTS = _int("PROTRACK_LOCKOUT_MAX_FAILED_ATTEMPTS", 5)
LOCKOUT_WINDOW_MINUTES = _int("PROTRACK_LOCKOUT_WINDOW_MINUTES", 15)
LOCKOUT_DURATION_MINUTES = _int("PROTRACK_LOCKOUT_DURATION_MINUTES", 30)
PASSWORD_EXPIRY_DAYS = _int("PROTRACK_PASSWORD_EXPIRY_DAYS", 0)  # 0 disables expiry
PASSWORD_HISTORY_COUNT = _int("PROTRACK_PASSWORD_HISTORY_COUNT", 5)
SESSION_IDLE_TIMEOUT_MINUTES = _int("PROTRACK_SESSION_IDLE_TIMEOUT_MINUTES", 0)  # 0 disables idle timeout

BASE_DIR = Path(__file__).resolve().parents[2]
UPLOAD_DIR = Path(os.getenv("PROTRACK_UPLOAD_DIR", BASE_DIR / "uploads"))
COMPANY_LOGO_DIR = UPLOAD_DIR / "company"

# Filesystem sandbox roots. Server-side path inputs (email attachments, folder
# imports) must resolve inside one of these directories.
_default_import_root = str(BASE_DIR / "import_sources")
IMPORT_SOURCE_ROOTS = [
    Path(p.strip()).expanduser().resolve()
    for p in os.getenv("PROTRACK_IMPORT_SOURCE_ROOTS", _default_import_root).split(os.pathsep)
    if p.strip()
]
_default_attachment_root = str(BASE_DIR / "uploads")
ATTACHMENT_ROOTS = [
    Path(p.strip()).expanduser().resolve()
    for p in os.getenv("PROTRACK_ATTACHMENT_ROOTS", _default_attachment_root).split(os.pathsep)
    if p.strip()
]

# Demo design-team users are for local development only; keep disabled for production imports.
ENABLE_DEMO_SEED = os.getenv("PROTRACK_ENABLE_DEMO_SEED", "").lower() in ("1", "true", "yes")

# Optional PostgreSQL RLS (R10) — default off; SQLite unaffected.
ENABLE_PG_RLS = _flag("PROTRACK_ENABLE_PG_RLS", "false")

# Internal Release (soft launch): skip forced password change redirects while testing.
# Set INTERNAL_RELEASE=false before production deployment.
INTERNAL_RELEASE = os.getenv("INTERNAL_RELEASE", "true").lower() in ("1", "true", "yes")

# --- Timesheet org policy pack (R2) -----------------------------------------
# Months that remain editable, counting back from the current month.
# 0 = current only, 2 = current + previous two (default).
TIMESHEET_EDITABLE_MONTHS_BACK = _int("PROTRACK_TIMESHEET_EDITABLE_MONTHS_BACK", 2)
# When true, the oldest still-editable month shows a soft-lock warning banner.
TIMESHEET_SOFT_LOCK_ENABLED = _flag("PROTRACK_TIMESHEET_SOFT_LOCK_ENABLED", "true")

# --- AI / LLM enrichment (R5) -----------------------------------------------
# heuristic = offline default (no external calls). openai = OpenAI-compatible API.
AI_PROVIDER = os.getenv("AI_PROVIDER", "heuristic").strip().lower() or "heuristic"
AI_API_KEY = os.getenv("AI_API_KEY", "").strip()
AI_BASE_URL = os.getenv("AI_BASE_URL", "https://api.openai.com/v1").strip() or "https://api.openai.com/v1"
AI_MODEL = os.getenv("AI_MODEL", "gpt-4o-mini").strip() or "gpt-4o-mini"

# --- Engineering management assistant (Phase 6) -----------------------------
# Uses the provider above. The key is read from the environment only and never
# returned by the API, logged or stored.
AI_ASSISTANT_ENABLED = _flag("AI_ASSISTANT_ENABLED", "true")
AI_TEMPERATURE = max(0.0, min(1.0, _int("AI_TEMPERATURE_PERCENT", 10) / 100))
AI_MAX_TOKENS = max(200, min(4000, _int("AI_MAX_TOKENS", 1200)))
AI_TIMEOUT_SECONDS = max(5, min(120, _int("AI_TIMEOUT_SECONDS", 30)))
AI_MAX_TOOL_ROUNDS = max(1, min(8, _int("AI_MAX_TOOL_ROUNDS", 4)))
AI_RATE_LIMIT_PER_MINUTE = max(1, _int("AI_RATE_LIMIT_PER_MINUTE", 10))
AI_MAX_INPUT_CHARS = max(200, min(8000, _int("AI_MAX_INPUT_CHARS", 2000)))


def security_config_problems() -> list[str]:
    """Secret misconfigurations that must stop a production-like process.

    Messages name the variable to set. They never include the secret value.
    Operational flags (for example INTERNAL_RELEASE) stay advisory.
    """
    problems: list[str] = []
    configured_secret = os.getenv("PROTRACK_SECRET_KEY")
    if configured_secret is None or not configured_secret.strip() or configured_secret.strip() == DEV_DEFAULT_SECRET_KEY:
        problems.append(
            "PROTRACK_SECRET_KEY is unset or using the insecure development default. "
            "Set a unique value in the environment before starting ProTrack."
        )
    if not os.getenv("PROTRACK_ENCRYPTION_KEY", "").strip():
        problems.append(
            "PROTRACK_ENCRYPTION_KEY is not set. "
            "Set a Fernet key in the environment before starting ProTrack. "
            "It encrypts stored secrets such as SMTP passwords."
        )
    if enforces_production_security():
        if os.getenv("INTERNAL_RELEASE", "true").strip().lower() in {"1", "true", "yes", "on"}:
            problems.append(
                "INTERNAL_RELEASE must be false when production security is enforced. "
                "Forced password change cannot be bypassed."
            )
        database_url = os.getenv("DATABASE_URL", "").strip().lower()
        if not database_url.startswith("postgresql"):
            problems.append(
                "DATABASE_URL must be a PostgreSQL URL when production security is enforced. "
                "The URL is not included in this message."
            )
        elif any(token in database_url for token in ("protrack_migrator", "protrack_bootstrap")):
            problems.append(
                "DATABASE_URL must use the application role when production security is enforced. "
                "The migration and bootstrap roles are refused. The URL is not included in this message."
            )
    return problems


def security_config_warnings() -> list[str]:
    """Non-blocking advisories surfaced at startup (never prevent boot)."""
    warnings: list[str] = []
    if INTERNAL_RELEASE:
        warnings.append(
            "INTERNAL_RELEASE is true (forced password change is bypassed)."
        )
    return warnings


def assert_production_security() -> list[str]:
    """Validate secrets before serving.

    Development and test log problems and continue, so local setup and pytest
    keep working. Production and every other environment stop startup when a
    secret is missing or still the development default, then bind encryption
    to ``PROTRACK_ENCRYPTION_KEY``.
    """
    problems = security_config_problems()
    if enforces_production_security():
        if problems:
            raise RuntimeError(
                "Refusing to start: insecure configuration.\n  - "
                + "\n  - ".join(problems)
            )
        from app.core import crypto

        crypto.activate_configured_encryption_key()
    return problems + security_config_warnings()
