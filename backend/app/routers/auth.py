from datetime import datetime, timedelta, timezone
from hashlib import sha256
from secrets import token_urlsafe
from uuid import uuid4
from fastapi import APIRouter, BackgroundTasks, Depends, HTTPException, Request, Response, WebSocketException, status
from fastapi.security import OAuth2PasswordRequestForm
from fastapi.security.utils import get_authorization_scheme_param
from pydantic import EmailStr, Field
from sqlalchemy.orm import Session
from jose import jwt, JWTError
from starlette.requests import HTTPConnection

from app.core.database import SessionLocal, get_db
from app.core.config import settings
from app.core.security import verify_password, get_password_hash, create_access_token
from app.core.rate_limit import limit_requests
from app.models import models
from app.schemas import schemas
from app.services.recovery_email import recovery_mail_configured, send_password_reset

router = APIRouter(prefix="/auth", tags=["auth"])

SESSION_COOKIE = "neurostack_session"
TELEMETRY_PROTOCOL = "neurostack.telemetry.v1"
_DUMMY_PASSWORD_HASH = get_password_hash("dummy-password-only-for-timing")

# Dependency to get current user
def get_current_user(request: HTTPConnection, db: Session = Depends(get_db)) -> models.User:
    return get_authenticated_session(request, db)[0]


def get_authenticated_session(request: HTTPConnection, db: Session):
    credentials_exception = HTTPException(
        status_code=status.HTTP_401_UNAUTHORIZED,
        detail="Could not validate credentials",
        headers={"WWW-Authenticate": "Bearer"},
    )
    scheme, authorization = get_authorization_scheme_param(request.headers.get("authorization"))
    token = authorization if scheme.lower() == "bearer" else None
    session_cookie = request.cookies.get(SESSION_COOKIE)
    token_value = token or session_cookie
    if not token_value:
        raise credentials_exception
    if not token and request.scope.get("method", "") not in {"GET", "HEAD", "OPTIONS"}:
        require_browser_origin(request)
    try:
        payload = jwt.decode(token_value, settings.SECRET_KEY, algorithms=[settings.ALGORITHM], options={"require_exp": True})
        username = payload["sub"]
    except (JWTError, KeyError) as error:
        raise credentials_exception from error

    user = db.query(models.User).filter(models.User.username == username).first()
    if user is None:
        raise credentials_exception
    session_id = payload.get("jti")
    session = db.get(models.BrowserSession, session_id) if session_id else None
    if not is_active_session(session, user.id):
        raise credentials_exception
    return user, session


def is_active_session(session, user_id: int) -> bool:
    return session is not None and session.user_id == user_id and session.expires_at > utc_now()


def utc_now():
    return datetime.now(timezone.utc).replace(tzinfo=None)


def require_browser_origin(request: HTTPConnection):
    if request.headers.get("origin") not in settings.CORS_ORIGINS:
        raise HTTPException(status_code=403, detail="This action must come from the NeuroStack site.")


@router.post("/socket-ticket")
def issue_socket_ticket(request: Request, db: Session = Depends(get_db)):
    require_browser_origin(request)
    user, session = get_authenticated_session(request, db)
    expires = min(session.expires_at, utc_now() + timedelta(seconds=30))
    payload = {"sub": str(user.id), "jti": session.id, "aud": TELEMETRY_PROTOCOL,
               "exp": expires.replace(tzinfo=timezone.utc)}
    return {"ticket": jwt.encode(payload, settings.SECRET_KEY, algorithm=settings.ALGORITHM)}


def authenticate_socket(request: HTTPConnection, db: Session):
    require_browser_origin(request)
    protocols = request.scope.get("subprotocols", [])
    if TELEMETRY_PROTOCOL not in protocols:
        user, session = get_authenticated_session(request, db)
        return user, session.id, None
    try:
        if len(protocols) != 2 or protocols[0] != TELEMETRY_PROTOCOL:
            raise ValueError("Unexpected telemetry protocols")
        payload = jwt.decode(protocols[1], settings.SECRET_KEY, algorithms=[settings.ALGORITHM],
                             audience=TELEMETRY_PROTOCOL, options={"require_exp": True, "require_aud": True})
        user_id = int(payload["sub"])
        session = db.get(models.BrowserSession, payload["jti"])
        user = db.get(models.User, user_id) if is_active_session(session, user_id) else None
    except (JWTError, KeyError, TypeError, ValueError) as error:
        raise HTTPException(status_code=401, detail="Invalid telemetry ticket.") from error
    if user is None:
        raise HTTPException(status_code=401, detail="Telemetry session expired.")
    return user, session.id, TELEMETRY_PROTOCOL


def verify_telemetry_session(user_id: int, session_id: str):
    with SessionLocal() as db:
        if not is_active_session(db.get(models.BrowserSession, session_id), user_id):
            raise HTTPException(status_code=401, detail="Telemetry session expired.")


def authorize_workspace(request: HTTPConnection, db: Session = Depends(get_db)):
    if request.scope["type"] == "websocket":
        try:
            user, session_id, protocol = authenticate_socket(request, db)
            request.state.socket_auth = (session_id, user.id, protocol)
            return user
        except HTTPException as error:
            raise WebSocketException(code=status.WS_1008_POLICY_VIOLATION) from error

    user = get_current_user(request, db)
    method = request.scope.get("method")
    if method in {"GET", "HEAD", "OPTIONS"} or user.role == "admin":
        return user
    path = request.url.path.rstrip("/")
    if user.role == "manager" and not path.startswith(f"{settings.API_V1_STR}/v1/executive-brain/autonomous"):
        return user
    permitted_staff_actions = {
        f"{settings.API_V1_STR}/registration/lookup",
        f"{settings.API_V1_STR}/ai/chat",
    }
    if user.role == "staff" and method == "POST":
        adjustment_route = path.startswith(f"{settings.API_V1_STR}/inventory/") and path.endswith("/adjust")
        if path in permitted_staff_actions or adjustment_route:
            return user
    raise HTTPException(status_code=403, detail="Not enough permissions")

# Helper dependency to check roles
def check_role(allowed_roles: list):
    def dependency(current_user: models.User = Depends(get_current_user)):
        if current_user.role not in allowed_roles:
            raise HTTPException(
                status_code=status.HTTP_403_FORBIDDEN,
                detail="Not enough permissions"
            )
        return current_user
    return dependency

# JSON Login (easier for React/Next.js frontend)
class LoginRequest(schemas.BaseModel):
    username: str = Field(min_length=1, max_length=254)
    password: str = Field(min_length=1, max_length=72)


def authenticate(request: Request, username: str, password: str, db: Session):
    limit_requests(request, "login", count=12, seconds=300)
    identity = username.strip()
    user = None
    if 0 < len(identity) <= 254:
        user = db.query(models.User).filter(models.User.username == identity).first()
        if user is None:
            user = db.query(models.User).filter(models.User.email == identity).first()
    valid = len(password.encode("utf-8")) <= 72 and verify_password(
        password, user.hashed_password if user else _DUMMY_PASSWORD_HASH,
    )
    if user is None or not valid:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="The sign-in details were not accepted.",
            headers={"WWW-Authenticate": "Bearer"},
        )

    return user


@router.post("/login", response_model=schemas.Token)
def login_json(request: Request, login_data: LoginRequest, db: Session = Depends(get_db)):
    user = authenticate(request, login_data.username, login_data.password, db)
    token, _ = issue_session_token(db, user)
    return {"access_token": token, "token_type": "bearer"}


@router.post("/login-form", response_model=schemas.Token)
def login_form(request: Request, form_data: OAuth2PasswordRequestForm = Depends(), db: Session = Depends(get_db)):
    user = authenticate(request, form_data.username, form_data.password, db)
    token, _ = issue_session_token(db, user)
    return {"access_token": token, "token_type": "bearer"}


def issue_session_token(db: Session, user: models.User):
    now = utc_now()
    lifetime = timedelta(minutes=settings.ACCESS_TOKEN_EXPIRE_MINUTES)
    session_id = str(uuid4())
    db.query(models.BrowserSession).filter(models.BrowserSession.expires_at <= now).delete(synchronize_session=False)
    db.add(models.BrowserSession(id=session_id, user_id=user.id, expires_at=now + lifetime))
    db.commit()
    return create_access_token(user.username, lifetime, session_id), int(lifetime.total_seconds())


@router.post("/session", response_model=schemas.UserResponse)
def start_browser_session(request: Request, response: Response, login_data: LoginRequest, db: Session = Depends(get_db)):
    require_browser_origin(request)
    user = authenticate(request, login_data.username, login_data.password, db)
    token, max_age = issue_session_token(db, user)
    response.set_cookie(
        SESSION_COOKIE, token, max_age=max_age, httponly=True,
        samesite="lax", secure=settings.is_production, path="/",
    )
    response.headers["Cache-Control"] = "no-store"
    return user


@router.post("/logout", status_code=204)
def end_browser_session(request: Request, db: Session = Depends(get_db)):
    require_browser_origin(request)
    token = request.cookies.get(SESSION_COOKIE)
    if token:
        try:
            payload = jwt.decode(token, settings.SECRET_KEY, algorithms=[settings.ALGORITHM], options={"require_exp": True})
            session_id = payload.get("jti")
        except JWTError:
            session_id = None
        if session_id:
            session = db.get(models.BrowserSession, session_id)
            if session:
                db.delete(session)
                db.commit()
    response = Response(status_code=204, headers={"Cache-Control": "no-store"})
    response.delete_cookie(SESSION_COOKIE, httponly=True, samesite="lax", secure=settings.is_production, path="/")
    return response

@router.get("/me", response_model=schemas.UserResponse)
def read_users_me(current_user: models.User = Depends(get_current_user)):
    return current_user


class RecoveryRequest(schemas.BaseModel):
    email: EmailStr


class ResetRequest(schemas.BaseModel):
    token: str = Field(min_length=43, max_length=64, pattern=r"^[A-Za-z0-9_-]+$")
    password: str = Field(min_length=12, max_length=72)


@router.post("/recovery", status_code=202)
def request_recovery(request: Request, details: RecoveryRequest, tasks: BackgroundTasks, db: Session = Depends(get_db)):
    require_browser_origin(request)
    limit_requests(request, "password-recovery", count=4, seconds=900)
    if not recovery_mail_configured():
        raise HTTPException(status_code=503, detail="Email recovery isn’t configured. Contact your workspace administrator.")

    user = db.query(models.User).filter(models.User.email == details.email).first()
    if user:
        token = token_urlsafe(32)
        now = utc_now()
        db.query(models.PasswordReset).filter(models.PasswordReset.expires_at <= now).delete(synchronize_session=False)
        db.add(models.PasswordReset(
            token_hash=sha256(token.encode()).hexdigest(), user_id=user.id,
            expires_at=now + timedelta(minutes=30),
        ))
        db.commit()
        tasks.add_task(send_password_reset, user.email, token)
    return {"message": "If this email is registered, you’ll receive a password reset link shortly."}


@router.post("/reset", status_code=204)
def reset_password(request: Request, details: ResetRequest, db: Session = Depends(get_db)):
    require_browser_origin(request)
    limit_requests(request, "password-reset", count=8, seconds=900)
    if len(details.password.encode("utf-8")) > 72:
        raise HTTPException(status_code=422, detail="Use a password with at most 72 UTF-8 bytes.")
    now = utc_now()
    token_hash = sha256(details.token.encode()).hexdigest()
    reset = db.get(models.PasswordReset, token_hash)
    if not reset or reset.used_at or reset.expires_at <= now:
        raise HTTPException(status_code=400, detail="This reset link is invalid, expired, or already used.")

    password_hash = get_password_hash(details.password)
    user = db.query(models.User).filter(models.User.id == reset.user_id).with_for_update().first()
    consumed = db.query(models.PasswordReset).filter(
        models.PasswordReset.token_hash == token_hash,
        models.PasswordReset.used_at.is_(None), models.PasswordReset.expires_at > utc_now(),
    ).update({"used_at": now}, synchronize_session=False)
    if not user or consumed != 1:
        db.rollback()
        raise HTTPException(status_code=400, detail="This reset link is invalid, expired, or already used.")
    db.query(models.PasswordReset).filter(models.PasswordReset.user_id == user.id).delete(synchronize_session=False)
    db.query(models.BrowserSession).filter(models.BrowserSession.user_id == user.id).delete(synchronize_session=False)
    user.hashed_password = password_hash
    db.commit()
