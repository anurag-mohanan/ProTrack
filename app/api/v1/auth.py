import logging
from datetime import UTC, datetime, timedelta
from typing import Annotated
from uuid import UUID

from fastapi import APIRouter, Depends, HTTPException, Request, status
from fastapi.security import OAuth2PasswordBearer, OAuth2PasswordRequestForm
from jwt.exceptions import InvalidTokenError
from sqlalchemy.orm import Session

from app.api.auth_deps import get_current_user, require_roles
from app.api.deps import get_db
from app.core.auth import create_access_token, decode_access_token
from app.core.config import ACCESS_TOKEN_EXPIRE_MINUTES, FRONTEND_URL
from app.core.request_context import get_client_ip, get_user_agent
from app.core.permissions import get_role_name, get_user_permission_keys, normalize_role_name
from app.core.timesheet_eligibility import (
    user_can_enter_own_timesheet,
    user_requires_timesheet,
)
from app.core.team_access import user_can_view_organization_chart
from app.core.access_control import (
    resolve_user_modules,
    resolve_user_special_permissions,
)
from app.core.module_actions import resolve_user_module_actions
from app.core.security import hash_password, verify_password
from app.crud.auth import (
    AuthFailureReason,
    authenticate_user,
    get_user_by_email,
    record_failed_login_attempt,
)
from app.crud import user as user_crud
from app.models.enums import ActivityAction, EntityType
from app.models.models import LoginSession, PasswordHistory, Team, User
from app.schemas.auth import (
    ChangePasswordRequest,
    ChangePasswordResponse,
    CurrentUserRead,
    LoginRequest,
    Token,
    TokenPayload,
    UserProfileRead,
)
from app.core.rate_limit import AUTH_LIMIT, limiter
from app.core.release_mode import effective_must_change_password
from app.services.activity_service import OUTCOME_FAILURE, OUTCOME_SUCCESS, log_activity
from app.services.user_team_service import list_user_team_assignments

router = APIRouter(prefix="/auth", tags=["auth"])
logger = logging.getLogger(__name__)

oauth2_scheme = OAuth2PasswordBearer(tokenUrl="/api/v1/auth/token")

_AUTH_FAILURE_LOG_MESSAGES = {
    AuthFailureReason.user_not_found: "Login failed: user not found",
    AuthFailureReason.wrong_password: "Login failed: wrong password",
    AuthFailureReason.inactive: "Login failed: inactive account",
    AuthFailureReason.deleted: "Login failed: deleted account",
    AuthFailureReason.archived: "Login failed: archived account",
    AuthFailureReason.locked: "Login failed: locked account",
}


def get_token_payload(
    token: Annotated[str, Depends(oauth2_scheme)],
) -> TokenPayload:
    try:
        return decode_access_token(token)
    except InvalidTokenError as exc:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Could not validate credentials",
            headers={"WWW-Authenticate": "Bearer"},
        ) from exc


def _team_context(db: Session, user: User) -> tuple[UUID | None, str | None, list[UUID], list[str]]:
    assignments = list_user_team_assignments(db, user.id)
    team_ids: list[UUID] = []
    team_names: list[str] = []
    primary_team_id: UUID | None = user.team_id
    primary_team_name: str | None = None
    for membership in assignments:
        team = db.get(Team, membership.team_id)
        if team is None:
            continue
        team_ids.append(team.id)
        team_names.append(team.name)
        if membership.is_primary or membership.team_id == user.team_id:
            primary_team_id = team.id
            primary_team_name = team.name
    if primary_team_id is not None and primary_team_name is None:
        team = db.get(Team, primary_team_id)
        primary_team_name = team.name if team is not None else None
    if not team_ids and user.team_id is not None:
        team = db.get(Team, user.team_id)
        if team is not None:
            team_ids = [team.id]
            team_names = [team.name]
            primary_team_name = team.name
    return primary_team_id, primary_team_name, team_ids, team_names


def _issue_token(
    db: Session,
    user: User,
    *,
    impersonator_id: UUID | None = None,
) -> Token:
    role_name = get_role_name(db, user)
    team_id, team_name, team_ids, team_names = _team_context(db, user)
    try:
        access_token = create_access_token(
            user_id=user.id,
            email=user.email,
            name=f"{user.first_name} {user.last_name}",
            role=role_name,
            permissions=get_user_permission_keys(db, user),
            team_id=team_id,
            team_name=team_name,
            team_ids=team_ids,
            team_names=team_names,
            impersonator_id=impersonator_id,
            token_version=getattr(user, "token_version", 0) or 0,
            tenant_id=user.tenant_id,
        )
    except Exception:
        logger.exception("JWT generation failed for user_id=%s email=%s", user.id, user.email)
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="Incorrect email or password",
        ) from None
    return Token(access_token=access_token)


def _log_failed_login(
    db: Session,
    email: str,
    reason: AuthFailureReason | None,
) -> None:
    if reason is not None:
        log_template = _AUTH_FAILURE_LOG_MESSAGES.get(reason)
        if log_template:
            logger.warning(log_template)

    try:
        existing = get_user_by_email(db, email)
        if existing is None:
            from app.db.auth_lookup import record_pre_tenant_auth_failure

            record_pre_tenant_auth_failure(
                db,
                email=email,
                reason=reason.value if reason else "user_not_found",
            )
            return
        if reason == AuthFailureReason.wrong_password:
            record_failed_login_attempt(db, existing)
        log_activity(
            db,
            user=existing,
            entity_type=EntityType.user,
            entity_id=existing.id,
            action=ActivityAction.login_failed,
            new_value=f"{email}:{reason.value if reason else 'unknown'}",
            outcome=OUTCOME_FAILURE,
            module="auth",
        )
    except Exception:
        db.rollback()
        logger.warning("Authentication event was not stored. category=auth_event_failed")


def _record_login_session(db: Session, user: User) -> None:
    """Record an active login session for device visibility (best-effort)."""
    try:
        session = LoginSession(
            user_id=user.id,
            token_version=int(getattr(user, "token_version", 0) or 0),
            ip_address=get_client_ip(),
            user_agent=get_user_agent(),
            created_at=datetime.now(UTC),
            last_seen_at=datetime.now(UTC),
            expires_at=datetime.now(UTC) + timedelta(minutes=ACCESS_TOKEN_EXPIRE_MINUTES),
            revoked=False,
        )
        db.add(session)
        db.commit()
    except Exception:
        db.rollback()
        logger.exception("Failed to record login session for user_id=%s", user.id)


def _password_reused(db: Session, user: User, new_password: str, history_count: int) -> bool:
    """True if new_password matches the current or any recent historical hash."""
    if verify_password(new_password, user.password_hash):
        return True
    if history_count <= 0:
        return False
    recent = (
        db.query(PasswordHistory)
        .filter(PasswordHistory.user_id == user.id)
        .order_by(PasswordHistory.created_at.desc())
        .limit(history_count)
        .all()
    )
    return any(verify_password(new_password, row.password_hash) for row in recent)


def _save_password_history(db: Session, user: User, previous_hash: str, history_count: int) -> None:
    db.add(PasswordHistory(user_id=user.id, password_hash=previous_hash))
    # Trim to the retained window.
    if history_count > 0:
        rows = (
            db.query(PasswordHistory)
            .filter(PasswordHistory.user_id == user.id)
            .order_by(PasswordHistory.created_at.desc())
            .offset(history_count)
            .all()
        )
        for row in rows:
            db.delete(row)


def _complete_login(db: Session, user: User) -> Token:
    user.last_login = datetime.now(UTC)
    user.failed_login_count = 0
    user.locked_until = None
    db.add(user)
    db.commit()
    db.refresh(user)
    _record_login_session(db, user)
    log_activity(
        db,
        user=user,
        entity_type=EntityType.user,
        entity_id=user.id,
        action=ActivityAction.user_logged_in,
        new_value=user.email,
        outcome=OUTCOME_SUCCESS,
        module="auth",
    )
    return _issue_token(db, user)


def _build_current_user_read(
    db: Session,
    user: User,
    token_payload: TokenPayload | None = None,
) -> CurrentUserRead:
    impersonator_name = None
    impersonator_id = token_payload.impersonator_id if token_payload else None
    if impersonator_id is not None:
        impersonator = db.get(User, impersonator_id)
        if impersonator is not None:
            impersonator_name = f"{impersonator.first_name} {impersonator.last_name}"
    role_name = get_role_name(db, user)
    _, team_name, team_ids, team_names = _team_context(db, user)
    from app.services.stream_scope_service import (
        can_view_all_streams,
        get_user_relevant_stream_ids,
        stream_display_name,
    )
    from app.core.data_scope import data_scope_to_dict, resolve_data_scope

    relevant_stream_ids = sorted(get_user_relevant_stream_ids(db, user), key=str)
    scope_ctx = resolve_data_scope(db, user)
    return CurrentUserRead(
        id=user.id,
        email=user.email,
        first_name=user.first_name,
        last_name=user.last_name,
        role_id=user.role_id,
        role_name=role_name,
        team_id=user.team_id,
        team_name=team_name,
        team_ids=team_ids,
        team_names=team_names,
        stream_id=user.stream_id,
        stream_name=stream_display_name(db, user.stream_id),
        relevant_stream_ids=relevant_stream_ids,
        can_view_all_streams=can_view_all_streams(db, user),
        is_active=user.is_active,
        must_change_password=effective_must_change_password(user.must_change_password),
        last_login=user.last_login,
        impersonator_id=impersonator_id,
        impersonator_name=impersonator_name,
        module_access=resolve_user_modules(user, role_name),
        special_permissions=resolve_user_special_permissions(user, role_name),
        module_actions=resolve_user_module_actions(
            user, role_name, resolve_user_modules(user, role_name)
        ),
        requires_timesheet=user_requires_timesheet(user),
        can_enter_own_timesheet=user_can_enter_own_timesheet(db, user),
        can_view_organization_chart=user_can_view_organization_chart(db, user),
        data_scope=data_scope_to_dict(scope_ctx),
    )


def _handle_login(db: Session, email: str, password: str) -> Token:
    try:
        user, reason = authenticate_user(db, email=email, password=password)
    except Exception:
        logger.exception("Database error during login for email=%s", email)
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Incorrect email or password",
            headers={"WWW-Authenticate": "Bearer"},
        ) from None

    if user is None:
        _log_failed_login(db, email, reason)
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Incorrect email or password",
            headers={"WWW-Authenticate": "Bearer"},
        )

    from app.services.security_policy_service import (
        SSO_PRIVILEGED_ROLES,
        get_effective_policy,
        sso_break_glass,
    )

    policy = get_effective_policy(db)
    if policy.require_sso_for_admins and not sso_break_glass():
        role_name = get_role_name(db, user)
        if role_name in SSO_PRIVILEGED_ROLES:
            raise HTTPException(
                status_code=status.HTTP_403_FORBIDDEN,
                detail=(
                    "Administrator password login is disabled. "
                    "Sign in with Microsoft SSO, or set PROTRACK_SSO_BREAK_GLASS=true."
                ),
            )

    return _complete_login(db, user)


@router.post("/login", response_model=Token)
@limiter.limit(AUTH_LIMIT)
def login_json(request: Request, body: LoginRequest, db: Session = Depends(get_db)):
    return _handle_login(db, body.email, body.password)


@router.post("/token", response_model=Token)
@limiter.limit(AUTH_LIMIT)
def login_form(
    request: Request,
    form: OAuth2PasswordRequestForm = Depends(),
    db: Session = Depends(get_db),
):
    """OAuth2-compatible token endpoint for Swagger Authorize (username = email)."""
    return _handle_login(db, form.username, form.password)


@router.post("/logout")
def logout(
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    log_activity(
        db,
        user=current_user,
        entity_type=EntityType.user,
        entity_id=current_user.id,
        action=ActivityAction.user_logged_out,
        new_value=current_user.email,
    )
    return {"message": "Logged out successfully."}


@router.get("/me", response_model=CurrentUserRead)
def read_current_user(
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
    token_payload: TokenPayload = Depends(get_token_payload),
):
    return _build_current_user_read(db, current_user, token_payload)


@router.get("/me/profile", response_model=UserProfileRead)
def read_current_user_profile(
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    from app.services.user_profile_service import get_user_profile

    return get_user_profile(db, current_user)


@router.post("/change-password", response_model=ChangePasswordResponse)
@limiter.limit(AUTH_LIMIT)
def change_password(
    request: Request,
    body: ChangePasswordRequest,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    if body.new_password != body.confirm_password:
        raise HTTPException(
            status_code=status.HTTP_422_UNPROCESSABLE_ENTITY,
            detail="New password and confirmation do not match.",
        )
    if not verify_password(body.current_password, current_user.password_hash):
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Current password is incorrect.",
        )
    from app.services.security_policy_service import get_effective_policy

    history_count = get_effective_policy(db).password_history_count
    if verify_password(body.new_password, current_user.password_hash):
        raise HTTPException(
            status_code=status.HTTP_422_UNPROCESSABLE_ENTITY,
            detail="New password must be different from your current password.",
        )
    if history_count > 0 and _password_reused(db, current_user, body.new_password, history_count):
        raise HTTPException(
            status_code=status.HTTP_422_UNPROCESSABLE_ENTITY,
            detail=f"New password must not match your last {history_count} passwords.",
        )
    previous_hash = current_user.password_hash
    current_user.password_hash = hash_password(body.new_password)
    current_user.must_change_password = False
    current_user.password_changed_at = datetime.now(UTC)
    _save_password_history(db, current_user, previous_hash, history_count)
    db.add(current_user)
    db.commit()
    db.refresh(current_user)
    log_activity(
        db,
        user=current_user,
        entity_type=EntityType.user,
        entity_id=current_user.id,
        action=ActivityAction.password_changed,
        new_value=current_user.email,
    )
    return ChangePasswordResponse(
        message="Password updated successfully.",
        must_change_password=False,
    )


@router.post("/refresh", response_model=Token)
def refresh_token(
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    """Mint a fresh access token (new issued-at) for the active user.

    Used by the client to keep an active session alive under idle-timeout
    without forcing a re-login. Rejected automatically if the presented token
    is already stale (wrong token_version) or idle-expired.
    """
    return _issue_token(db, current_user)


@router.post("/logout-all-devices")
def logout_all_devices(
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    """Force-logout every session for the current user by bumping token_version.

    All previously issued JWTs (including the one making this call) become
    invalid immediately.
    """
    current_user.token_version = int(getattr(current_user, "token_version", 0) or 0) + 1
    db.add(current_user)
    db.query(LoginSession).filter(
        LoginSession.user_id == current_user.id,
        LoginSession.revoked.is_(False),
    ).update({LoginSession.revoked: True}, synchronize_session=False)
    db.commit()
    log_activity(
        db,
        user=current_user,
        entity_type=EntityType.user,
        entity_id=current_user.id,
        action=ActivityAction.user_logged_out,
        new_value="all_devices",
        outcome=OUTCOME_SUCCESS,
        module="auth",
    )
    return {"message": "All sessions have been signed out."}


@router.post("/impersonate/{user_id}", response_model=Token)
def impersonate_user(
    user_id: UUID,
    db: Session = Depends(get_db),
    admin: User = Depends(require_roles("Admin")),
):
    if admin.id == user_id:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Administrators cannot impersonate themselves.",
        )
    target = user_crud.get(db, user_id)
    if (
        target is None
        or not target.is_active
        or target.is_archived
        or target.is_deleted
        or target.tenant_id != admin.tenant_id
    ):
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="User not available for impersonation.",
        )
    log_activity(
        db,
        user=admin,
        entity_type=EntityType.user,
        entity_id=target.id,
        action=ActivityAction.admin_impersonation_started,
        old_value=str(admin.id),
        new_value=target.email,
        outcome=OUTCOME_SUCCESS,
        module="auth",
    )
    return _issue_token(db, target, impersonator_id=admin.id)


@router.post("/stop-impersonation", response_model=Token)
def stop_impersonation(
    db: Session = Depends(get_db),
    token_payload: TokenPayload = Depends(get_token_payload),
):
    if token_payload.impersonator_id is None:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Not currently impersonating a user.",
        )
    admin = db.get(User, token_payload.impersonator_id)
    if (
        admin is None
        or not admin.is_active
        or normalize_role_name(get_role_name(db, admin)) != normalize_role_name("Admin")
    ):
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="Administrator session is no longer valid.",
        )
    impersonated = db.get(User, token_payload.sub)
    log_activity(
        db,
        user=admin,
        entity_type=EntityType.user,
        entity_id=token_payload.sub,
        action=ActivityAction.admin_impersonation_stopped,
        new_value=impersonated.email if impersonated is not None else str(token_payload.sub),
    )
    return _issue_token(db, admin)


# --- OIDC / Azure AD (R10 spike) ---------------------------------------------

def _oidc_sso_allowed(db: Session) -> bool:
    from app.core.oidc import oidc_available
    from app.db.tenant_filter import use_tenant
    from app.models.commercial import PROSOHM_TENANT_ID
    from app.services import feature_flag_service, tenant_service

    if not oidc_available():
        return False
    # SSO availability is the Prosohm flag. The caller is not signed in yet,
    # so bind that tenant explicitly instead of reading a request header.
    with use_tenant(PROSOHM_TENANT_ID):
        tenant_service.ensure_prosohm_tenant(db)
        return feature_flag_service.is_enabled(db, "feature.sso", tenant_id=PROSOHM_TENANT_ID)


@router.get("/oidc/status")
def oidc_status(db: Session = Depends(get_db)):
    from app.core.oidc import oidc_enabled, oidc_testing

    return {
        "enabled": _oidc_sso_allowed(db),
        "oidc_enabled_env": oidc_enabled(),
        "testing": oidc_testing(),
    }


@router.get("/oidc/login")
def oidc_login(request: Request, db: Session = Depends(get_db)):
    from fastapi.responses import RedirectResponse

    from app.core.oidc import build_authorize_url, make_state, new_nonce

    if not _oidc_sso_allowed(db):
        raise HTTPException(status_code=404, detail="SSO is not enabled")
    nonce = new_nonce()
    state = make_state(nonce)
    target = build_authorize_url(state, nonce)
    if target.startswith("/"):
        target = str(request.base_url).rstrip("/") + target
    return RedirectResponse(url=target, status_code=302)


@router.get("/oidc/testing-authorize")
def oidc_testing_authorize(
    request: Request,
    state: str,
    nonce: str = "testing",
    email: str = "admin@prosohm.com",
    sub: str = "oidc-test-subject",
):
    """Dev/test IdP stand-in. Refused outside development and test, even if OIDC_TESTING is set."""
    from fastapi.responses import RedirectResponse
    from urllib.parse import urlencode

    from app.core.oidc import oidc_testing

    if not oidc_testing():
        raise HTTPException(status_code=404, detail="OIDC testing mode is off")
    code = f"oidc-test:{sub}:{email.lower()}"
    callback = str(request.base_url).rstrip("/") + "/api/v1/auth/oidc/callback"
    return RedirectResponse(
        url=f"{callback}?{urlencode({'code': code, 'state': state})}",
        status_code=302,
    )


@router.get("/oidc/callback")
def oidc_callback(
    request: Request,
    db: Session = Depends(get_db),
    code: str | None = None,
    state: str | None = None,
    error: str | None = None,
    error_description: str | None = None,
):
    from fastapi.responses import RedirectResponse
    from urllib.parse import urlencode

    from app.core.oidc import (
        claims_email,
        claims_subject,
        exchange_code,
        frontend_sso_landing,
        oidc_available,
        parse_state,
        verify_id_token,
    )
    from app.services import oidc_service

    landing = frontend_sso_landing()
    login_error = f"{FRONTEND_URL.rstrip('/')}/login"

    def _fail(reason: str) -> RedirectResponse:
        return RedirectResponse(
            url=f"{login_error}?{urlencode({'sso_error': reason})}",
            status_code=302,
        )

    if not oidc_available() or not _oidc_sso_allowed(db):
        return _fail("sso_disabled")
    if error:
        logger.warning("OIDC IdP error: %s %s", error, error_description)
        return _fail(error)
    if not code or not state:
        return _fail("missing_code")

    try:
        state_payload = parse_state(state)
        if state_payload.get("purpose") != "oidc":
            return _fail("invalid_state")
        expected_nonce = state_payload.get("nonce")
        tokens = exchange_code(code)
        id_token = tokens.get("id_token")
        if not id_token:
            return _fail("missing_id_token")
        claims = verify_id_token(id_token, expected_nonce=expected_nonce)
        subject = claims_subject(claims)
        email = claims_email(claims)
        if not subject:
            return _fail("missing_subject")
        user, reason = oidc_service.resolve_user_for_oidc(
            db, subject=subject, email=email
        )
        if user is None:
            return _fail(reason or "link_failed")
        token = _complete_login(db, user)
        # Re-log with SSO context (activity already logged in _complete_login).
        log_activity(
            db,
            user=user,
            entity_type=EntityType.user,
            entity_id=user.id,
            action=ActivityAction.user_logged_in,
            new_value=f"sso:{email or subject}",
            outcome=OUTCOME_SUCCESS,
            module="auth.oidc",
        )
        db.commit()
        fragment = urlencode(
            {"access_token": token.access_token, "token_type": token.token_type}
        )
        return RedirectResponse(url=f"{landing}#{fragment}", status_code=302)
    except Exception:
        logger.exception("OIDC callback failed")
        db.rollback()
        return _fail("callback_failed")
