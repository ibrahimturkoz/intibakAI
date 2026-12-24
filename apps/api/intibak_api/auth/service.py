import hashlib
import secrets
from collections.abc import Callable
from dataclasses import dataclass
from datetime import UTC, datetime, timedelta
from typing import Any, NoReturn, cast
from uuid import UUID, uuid4

from sqlalchemy import select
from sqlalchemy.orm import Session, sessionmaker

from intibak_api.audit import append_audit_log
from intibak_api.auth import totp
from intibak_api.auth.base import MFA_REQUIRED_ROLES, Principal, Role
from intibak_api.auth.captcha import CaptchaVerifier, create_captcha_verifier
from intibak_api.auth.mailer import Mailer, create_mailer
from intibak_api.auth.passwords import (
    BreachChecker,
    HIBPBreachChecker,
    NullBreachChecker,
    burn_verify_time,
    check_password_policy,
    hash_password,
    needs_rehash,
    verify_password,
)
from intibak_api.auth.ratelimit import RateLimiter, create_rate_limiter
from intibak_api.config import Settings
from intibak_api.models.auth import AuthSession, Credential, OneTimeToken
from intibak_api.models.entities import Role as RoleRow
from intibak_api.models.entities import User

PURPOSE_EMAIL_VERIFY = "email_verify"
PURPOSE_PASSWORD_RESET = "password_reset"
PURPOSE_MFA_CHALLENGE = "mfa_challenge"
MFA_MAX_ATTEMPTS = 5
PUBLIC_FORM_LIMIT_PER_IP = 10


class AuthFlowError(Exception):
    def __init__(self, status_code: int, detail: str, retry_after: int | None = None) -> None:
        super().__init__(detail)
        self.status_code = status_code
        self.detail = detail
        self.retry_after = retry_after


@dataclass(frozen=True)
class ClientInfo:
    ip: str
    user_agent: str


@dataclass(frozen=True)
class IssuedSession:
    session_id: UUID
    access_token: str
    refresh_token: str
    principal: Principal


@dataclass(frozen=True)
class MfaChallenge:
    challenge_token: str
    setup_required: bool


@dataclass(frozen=True)
class SessionInfo:
    id: UUID
    ip: str | None
    user_agent: str | None
    created_at: datetime
    last_used_at: datetime | None


def hash_token(token: str) -> str:
    return hashlib.sha256(token.encode("utf-8")).hexdigest()


def normalize_email(email: str) -> str:
    return email.strip().lower()


def is_allowed_domain(email: str, allowed: list[str]) -> bool:
    local, at, domain = email.rpartition("@")
    if not at or not local or not domain:
        return False
    return any(domain == item or domain.endswith(f".{item}") for item in allowed)


def _aware(moment: datetime) -> datetime:
    return moment if moment.tzinfo else moment.replace(tzinfo=UTC)


def _utcnow() -> datetime:
    return datetime.now(UTC)


class AuthService:
    def __init__(
        self,
        settings: Settings,
        session_factory: sessionmaker[Session],
        *,
        breach_checker: BreachChecker,
        mailer: Mailer,
        limiter: RateLimiter,
        captcha: CaptchaVerifier,
        clock: Callable[[], datetime] = _utcnow,
    ) -> None:
        self._settings = settings
        self._db = session_factory
        self._breach = breach_checker
        self.mailer = mailer
        self._limiter = limiter
        self._captcha = captcha
        self._clock = clock

    # --- registration & email verification ---------------------------------

    def register(
        self,
        email: str,
        password: str,
        display_name: str | None,
        client: ClientInfo,
        captcha_token: str | None,
    ) -> None:
        self._check_captcha(captcha_token, client)
        self._throttle_public_form("register", client)
        normalized = normalize_email(email)
        if not is_allowed_domain(normalized, self._settings.allowed_email_domains()):
            raise AuthFlowError(422, "Email domain is not allowed")
        self._validate_new_password(password, normalized)
        token: str | None = None
        with self._db() as db:
            existing = db.scalar(select(User).where(User.email == normalized))
            if existing is not None:
                self._audit(db, "auth.register_duplicate", existing.id, {"ip": client.ip})
                db.commit()
                return
            user = User(
                role=self._role(db, "student"),
                auth_subject=f"local:{uuid4()}",
                email=normalized,
                first_name=display_name,
            )
            db.add(user)
            db.flush()
            db.add(Credential(user_id=user.id, password_hash=hash_password(password)))
            token = self._new_token(
                db, user.id, PURPOSE_EMAIL_VERIFY, self._settings.email_verify_ttl_minutes
            )
            self._audit(db, "auth.register", user.id, {"ip": client.ip})
            db.commit()
        self.mailer.send(
            normalized,
            "IntibakAI e-posta doğrulama",
            f"{self._settings.web_base_url}/verify-email?token={token}",
        )

    def verify_email(self, token: str) -> None:
        with self._db() as db:
            row = self._load_token(db, token, PURPOSE_EMAIL_VERIFY)
            credential = self._credential(db, row.user_id)
            now = self._clock()
            row.used_at = now
            credential.email_verified_at = credential.email_verified_at or now
            self._audit(db, "auth.email_verified", row.user_id, {})
            db.commit()

    # --- login & MFA ----------------------------------------------------------

    def login(
        self,
        email: str,
        password: str,
        client: ClientInfo,
        captcha_token: str | None,
    ) -> IssuedSession | MfaChallenge:
        self._check_captcha(captcha_token, client)
        normalized = normalize_email(email)
        ip_key = f"login:ip:{client.ip}"
        account_key = f"login:account:{hash_token(normalized)}"
        window = self._settings.login_window_seconds
        with self._db() as db:
            if self._limiter.is_blocked(
                ip_key, self._settings.login_max_attempts_per_ip, window
            ) or self._limiter.is_blocked(
                account_key, self._settings.login_max_attempts_per_account, window
            ):
                self._audit(db, "auth.login_throttled", None, {"ip": client.ip})
                db.commit()
                raise AuthFlowError(429, "Too many attempts, try again later", window)

            user = db.scalar(
                select(User).where(User.email == normalized, User.deleted_at.is_(None))
            )
            credential = db.get(Credential, user.id) if user is not None else None
            if user is None or credential is None:
                burn_verify_time(password)
                self._login_failed(db, [ip_key, account_key], None, client, "unknown_account")
            if not verify_password(credential.password_hash, password):
                self._login_failed(db, [ip_key, account_key], user.id, client, "bad_password")
            if credential.email_verified_at is None:
                self._audit(db, "auth.login_unverified", user.id, {"ip": client.ip})
                db.commit()
                raise AuthFlowError(403, "Email address is not verified")

            self._limiter.reset(account_key)
            if needs_rehash(credential.password_hash):
                credential.password_hash = hash_password(password)
            if user.role.name in MFA_REQUIRED_ROLES or credential.totp_enabled_at is not None:
                challenge = self._new_token(
                    db, user.id, PURPOSE_MFA_CHALLENGE, self._settings.mfa_challenge_ttl_minutes
                )
                self._audit(db, "auth.mfa_challenge", user.id, {"ip": client.ip})
                db.commit()
                return MfaChallenge(challenge, setup_required=credential.totp_enabled_at is None)
            issued = self._issue_session(db, user, client, mfa_verified=False)
            db.commit()
            return issued

    def mfa_setup(self, challenge_token: str) -> tuple[str, str]:
        with self._db() as db:
            row = self._load_token(db, challenge_token, PURPOSE_MFA_CHALLENGE)
            credential = self._credential(db, row.user_id)
            if credential.totp_enabled_at is not None:
                raise AuthFlowError(409, "TOTP is already enabled")
            user = self._user(db, row.user_id)
            secret = totp.generate_secret()
            credential.totp_secret = secret
            credential.totp_last_step = None
            db.commit()
            return secret, totp.provisioning_uri(secret, user.email or str(user.id))

    def mfa_verify(self, challenge_token: str, code: str, client: ClientInfo) -> IssuedSession:
        with self._db() as db:
            row = self._load_token(db, challenge_token, PURPOSE_MFA_CHALLENGE)
            credential = self._credential(db, row.user_id)
            user = self._user(db, row.user_id)
            key = f"mfa:{user.id}"
            window = self._settings.login_window_seconds
            if self._limiter.is_blocked(key, MFA_MAX_ATTEMPTS, window):
                self._audit(db, "auth.mfa_throttled", user.id, {"ip": client.ip})
                db.commit()
                raise AuthFlowError(429, "Too many attempts, try again later", window)
            if credential.totp_secret is None:
                raise AuthFlowError(409, "TOTP setup is required")
            step = totp.verify(
                credential.totp_secret,
                code,
                at=self._clock(),
                last_used_step=credential.totp_last_step,
            )
            if step is None:
                self._limiter.record(key)
                self._audit(db, "auth.mfa_failed", user.id, {"ip": client.ip})
                db.commit()
                raise AuthFlowError(401, "Invalid verification code")
            self._limiter.reset(key)
            credential.totp_last_step = step
            if credential.totp_enabled_at is None:
                credential.totp_enabled_at = self._clock()
                self._audit(db, "auth.mfa_enabled", user.id, {"method": "totp"})
            row.used_at = self._clock()
            issued = self._issue_session(db, user, client, mfa_verified=True)
            db.commit()
            return issued

    # --- sessions ------------------------------------------------------------

    def resolve_access_token(self, access_token: str) -> Principal | None:
        with self._db() as db:
            session = db.scalar(
                select(AuthSession).where(
                    AuthSession.access_token_hash == hash_token(access_token),
                    AuthSession.revoked_at.is_(None),
                )
            )
            if session is None or _aware(session.access_expires_at) <= self._clock():
                return None
            user = db.get(User, session.user_id)
            if user is None or user.deleted_at is not None:
                return None
            if user.role.name in MFA_REQUIRED_ROLES and not session.mfa_verified:
                return None
            return self._principal(user, session.id)

    def refresh(self, refresh_token: str, client: ClientInfo) -> IssuedSession:
        token_hash = hash_token(refresh_token)
        now = self._clock()
        with self._db() as db:
            session = db.scalar(
                select(AuthSession).where(AuthSession.refresh_token_hash == token_hash)
            )
            if session is None:
                reused = db.scalar(
                    select(AuthSession).where(AuthSession.previous_refresh_token_hash == token_hash)
                )
                if reused is not None:
                    if reused.revoked_at is None:
                        reused.revoked_at = now
                        reused.revoke_reason = "refresh_reuse"
                    self._audit(
                        db,
                        "auth.refresh_reuse",
                        reused.user_id,
                        {"ip": client.ip, "session_id": str(reused.id)},
                    )
                    db.commit()
                raise AuthFlowError(401, "Invalid refresh token")
            if session.revoked_at is not None or _aware(session.refresh_expires_at) <= now:
                raise AuthFlowError(401, "Invalid refresh token")
            user = self._user(db, session.user_id)
            access, refresh = secrets.token_urlsafe(32), secrets.token_urlsafe(32)
            session.previous_refresh_token_hash = session.refresh_token_hash
            session.refresh_token_hash = hash_token(refresh)
            session.access_token_hash = hash_token(access)
            session.access_expires_at = now + timedelta(
                minutes=self._settings.access_token_ttl_minutes
            )
            session.last_used_at = now
            session.ip = client.ip
            self._audit(db, "auth.refresh", user.id, {"session_id": str(session.id)})
            db.commit()
            return IssuedSession(session.id, access, refresh, self._principal(user, session.id))

    def logout(self, principal: Principal) -> None:
        if principal.session_id is None:
            return
        with self._db() as db:
            session = db.get(AuthSession, principal.session_id)
            if session is not None and session.revoked_at is None:
                session.revoked_at = self._clock()
                session.revoke_reason = "logout"
                self._audit(db, "auth.logout", session.user_id, {"session_id": str(session.id)})
                db.commit()

    def list_sessions(self, user_id: UUID) -> list[SessionInfo]:
        now = self._clock()
        with self._db() as db:
            rows = db.scalars(
                select(AuthSession)
                .where(AuthSession.user_id == user_id, AuthSession.revoked_at.is_(None))
                .order_by(AuthSession.created_at.desc())
            ).all()
            return [
                SessionInfo(row.id, row.ip, row.user_agent, row.created_at, row.last_used_at)
                for row in rows
                if _aware(row.refresh_expires_at) > now
            ]

    def revoke_session(self, principal: Principal, session_id: UUID) -> None:
        with self._db() as db:
            session = db.get(AuthSession, session_id)
            if session is None:
                raise AuthFlowError(404, "Session not found")
            if session.user_id != principal.user_id:
                self._audit(
                    db,
                    "authz.denied",
                    principal.user_id,
                    {"resource": "auth_session", "session_id": str(session_id)},
                )
                db.commit()
                raise AuthFlowError(403, "Insufficient permissions")
            if session.revoked_at is None:
                session.revoked_at = self._clock()
                session.revoke_reason = "remote_logout"
                self._audit(
                    db, "auth.session_revoked", session.user_id, {"session_id": str(session_id)}
                )
                db.commit()

    def issue_session(
        self, user_id: UUID, client: ClientInfo, *, mfa_verified: bool
    ) -> IssuedSession:
        """Create a session for an already authenticated user (SSO callback, tests)."""
        with self._db() as db:
            issued = self._issue_session(
                db, self._user(db, user_id), client, mfa_verified=mfa_verified
            )
            db.commit()
            return issued

    # --- password reset --------------------------------------------------------

    def request_password_reset(self, email: str, client: ClientInfo) -> None:
        self._throttle_public_form("password_reset", client)
        normalized = normalize_email(email)
        token: str | None = None
        with self._db() as db:
            user = db.scalar(
                select(User).where(User.email == normalized, User.deleted_at.is_(None))
            )
            if user is None or db.get(Credential, user.id) is None:
                return
            now = self._clock()
            for pending in db.scalars(
                select(OneTimeToken).where(
                    OneTimeToken.user_id == user.id,
                    OneTimeToken.purpose == PURPOSE_PASSWORD_RESET,
                    OneTimeToken.used_at.is_(None),
                )
            ):
                pending.used_at = now
            token = self._new_token(
                db, user.id, PURPOSE_PASSWORD_RESET, self._settings.password_reset_ttl_minutes
            )
            self._audit(db, "auth.password_reset_requested", user.id, {"ip": client.ip})
            db.commit()
        self.mailer.send(
            normalized,
            "IntibakAI parola sıfırlama",
            f"{self._settings.web_base_url}/reset-password?token={token}",
        )

    def reset_password(self, token: str, new_password: str, client: ClientInfo) -> None:
        with self._db() as db:
            row = self._load_token(db, token, PURPOSE_PASSWORD_RESET)
            user = self._user(db, row.user_id)
            self._validate_new_password(new_password, user.email)
            credential = self._credential(db, user.id)
            now = self._clock()
            credential.password_hash = hash_password(new_password)
            row.used_at = now
            for session in db.scalars(
                select(AuthSession).where(
                    AuthSession.user_id == user.id, AuthSession.revoked_at.is_(None)
                )
            ):
                session.revoked_at = now
                session.revoke_reason = "password_reset"
            self._audit(db, "auth.password_reset", user.id, {"ip": client.ip})
            db.commit()
        self._limiter.reset(f"login:account:{hash_token(user.email or '')}")

    # --- helpers ----------------------------------------------------------------

    def _issue_session(
        self, db: Session, user: User, client: ClientInfo, *, mfa_verified: bool
    ) -> IssuedSession:
        now = self._clock()
        user_agent = client.user_agent[:255]
        has_previous = db.scalar(
            select(AuthSession.id).where(AuthSession.user_id == user.id).limit(1)
        )
        known_device = db.scalar(
            select(AuthSession.id)
            .where(
                AuthSession.user_id == user.id,
                AuthSession.ip == client.ip,
                AuthSession.user_agent == user_agent,
            )
            .limit(1)
        )
        access, refresh = secrets.token_urlsafe(32), secrets.token_urlsafe(32)
        session = AuthSession(
            user_id=user.id,
            access_token_hash=hash_token(access),
            access_expires_at=now + timedelta(minutes=self._settings.access_token_ttl_minutes),
            refresh_token_hash=hash_token(refresh),
            refresh_expires_at=now + timedelta(days=self._settings.refresh_token_ttl_days),
            mfa_verified=mfa_verified,
            ip=client.ip,
            user_agent=user_agent,
            last_used_at=now,
        )
        db.add(session)
        db.flush()
        self._audit(
            db,
            "auth.login_success",
            user.id,
            {"ip": client.ip, "session_id": str(session.id), "mfa": mfa_verified},
        )
        if has_previous is not None and known_device is None:
            self._audit(db, "auth.login_new_device", user.id, {"ip": client.ip})
            if user.email:
                self.mailer.send(
                    user.email,
                    "IntibakAI hesabınıza yeni bir cihazdan giriş yapıldı",
                    f"IP: {client.ip}. Siz değilseniz oturumları kapatın: "
                    f"{self._settings.web_base_url}/account/sessions",
                )
        return IssuedSession(session.id, access, refresh, self._principal(user, session.id))

    def _login_failed(
        self,
        db: Session,
        keys: list[str],
        user_id: UUID | None,
        client: ClientInfo,
        reason: str,
    ) -> NoReturn:
        for key in keys:
            self._limiter.record(key)
        self._audit(db, "auth.login_failed", user_id, {"ip": client.ip, "reason": reason})
        db.commit()
        raise AuthFlowError(401, "Invalid email or password")

    def _principal(self, user: User, session_id: UUID) -> Principal:
        return Principal(
            subject=user.auth_subject,
            role=cast(Role, user.role.name),
            display_name=user.first_name or user.email or user.auth_subject,
            user_id=user.id,
            session_id=session_id,
        )

    def _validate_new_password(self, password: str, email: str | None) -> None:
        problems = check_password_policy(password, email)
        if problems:
            raise AuthFlowError(422, "; ".join(problems))
        if self._breach.is_breached(password):
            raise AuthFlowError(422, "Password appears in a known data breach")

    def _check_captcha(self, token: str | None, client: ClientInfo) -> None:
        if not self._captcha.verify(token, client.ip):
            raise AuthFlowError(400, "Bot verification failed")

    def _throttle_public_form(self, name: str, client: ClientInfo) -> None:
        window = self._settings.login_window_seconds
        if not self._limiter.hit(f"{name}:ip:{client.ip}", PUBLIC_FORM_LIMIT_PER_IP, window):
            raise AuthFlowError(429, "Too many attempts, try again later", window)

    def _new_token(self, db: Session, user_id: UUID, purpose: str, ttl_minutes: int) -> str:
        token = secrets.token_urlsafe(32)
        db.add(
            OneTimeToken(
                user_id=user_id,
                purpose=purpose,
                token_hash=hash_token(token),
                expires_at=self._clock() + timedelta(minutes=ttl_minutes),
            )
        )
        return token

    def _load_token(self, db: Session, token: str, purpose: str) -> OneTimeToken:
        row = db.scalar(
            select(OneTimeToken).where(
                OneTimeToken.token_hash == hash_token(token),
                OneTimeToken.purpose == purpose,
            )
        )
        if row is None or row.used_at is not None or _aware(row.expires_at) <= self._clock():
            raise AuthFlowError(400, "Invalid or expired token")
        return row

    def _user(self, db: Session, user_id: UUID) -> User:
        user = db.get(User, user_id)
        if user is None or user.deleted_at is not None:
            raise AuthFlowError(401, "Account is not available")
        return user

    def _credential(self, db: Session, user_id: UUID) -> Credential:
        credential = db.get(Credential, user_id)
        if credential is None:
            raise AuthFlowError(401, "Account is not available")
        return credential

    def _role(self, db: Session, name: str) -> RoleRow:
        role = db.scalar(select(RoleRow).where(RoleRow.name == name))
        if role is None:
            role = RoleRow(name=name)
            db.add(role)
            db.flush()
        return role

    def _audit(
        self, db: Session, action: str, user_id: UUID | None, details: dict[str, Any]
    ) -> None:
        append_audit_log(
            db,
            action=action,
            resource_type="auth",
            resource_id=str(user_id) if user_id else None,
            actor_user_id=user_id,
            details=details,
        )


def build_auth_service(settings: Settings, session_factory: sessionmaker[Session]) -> AuthService:
    return AuthService(
        settings,
        session_factory,
        breach_checker=HIBPBreachChecker() if settings.hibp_enabled else NullBreachChecker(),
        mailer=create_mailer(settings),
        limiter=create_rate_limiter(settings),
        captcha=create_captcha_verifier(settings),
    )
