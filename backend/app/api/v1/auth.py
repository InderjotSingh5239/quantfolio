from datetime import datetime, timedelta, timezone
from fastapi import APIRouter, Depends, HTTPException, Request, status
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select

from app.api.deps import get_db, get_current_user
from app.core.config import settings
from app.core.rate_limit import limiter
from app.core.security import (
    hash_password,
    verify_password,
    create_access_token,
    create_refresh_token,
    decode_token,
    hash_sensitive_token,
    tokens_match,
    VERIFICATION_EXPIRE_MINUTES,
    RESET_EXPIRE_MINUTES,
)
from app.models.user import User
from app.schemas.common import ApiResponse
from app.schemas.auth import (
    RegisterRequest,
    LoginRequest,
    VerifyEmailRequest,
    ResendVerificationRequest,
    PasswordResetRequest,
    PasswordResetConfirm,
    RefreshRequest,
    TokenResponse,
    UserProfile,
)
from app.services.email_service import (
    generate_otp,
    send_verification_email,
    send_password_reset_email,
    EmailDeliveryError,
)

router = APIRouter(prefix="/auth", tags=["Authentication"])

_AUTH_LIMIT = "5/minute"


def _tokens(user: User) -> TokenResponse:
    return TokenResponse(
        access_token=create_access_token(user.id, user.email),
        refresh_token=create_refresh_token(user.id, user.email),
        email_verified=user.email_verified,
    )


def _api_error(status_code: int, code: str, message: str) -> HTTPException:
    return HTTPException(status_code=status_code, detail={"code": code, "message": message})


def _require_email_delivery() -> None:
    if settings.email_configured:
        return
    if settings.is_production:
        raise _api_error(
            503,
            "EMAIL_UNAVAILABLE",
            "Email delivery is not configured. Cannot complete this request.",
        )


@router.post("/register", response_model=ApiResponse[dict], status_code=status.HTTP_201_CREATED)
@limiter.limit(_AUTH_LIMIT)
async def register(request: Request, payload: RegisterRequest, db: AsyncSession = Depends(get_db)):
    _require_email_delivery()
    email = payload.email.lower().strip()
    existing = await db.execute(select(User).where(User.email == email))
    if existing.scalar_one_or_none():
        raise _api_error(409, "EMAIL_ALREADY_REGISTERED", "An account with this email already exists.")

    otp = generate_otp()
    user = User(
        email=email,
        hashed_password=hash_password(payload.password),
        email_verified=False,
        verification_token=hash_sensitive_token(otp),
        verification_token_expires_at=datetime.now(timezone.utc) + timedelta(minutes=VERIFICATION_EXPIRE_MINUTES),
    )
    db.add(user)
    await db.commit()
    await db.refresh(user)
    try:
        await send_verification_email(email, otp)
    except EmailDeliveryError as exc:
        raise _api_error(503, "EMAIL_UNAVAILABLE", str(exc)) from exc
    return ApiResponse(
        data={"id": user.id, "email": user.email, "email_verified": False, "message": "Check your inbox for a 6-digit verification code."}
    )


async def _issue_new_otp(user: User) -> str:
    otp = generate_otp()
    user.verification_token = hash_sensitive_token(otp)
    user.verification_token_expires_at = datetime.now(timezone.utc) + timedelta(minutes=VERIFICATION_EXPIRE_MINUTES)
    return otp


@router.post("/verify-email", response_model=ApiResponse[TokenResponse])
@limiter.limit(_AUTH_LIMIT)
async def verify_email(request: Request, payload: VerifyEmailRequest, db: AsyncSession = Depends(get_db)):
    email = payload.email.lower().strip()
    res = await db.execute(select(User).where(User.email == email))
    user = res.scalar_one_or_none()
    if not user or not user.verification_token:
        raise _api_error(400, "INVALID_OR_EXPIRED_TOKEN", "Invalid verification code.")
    expires = user.verification_token_expires_at
    if expires and expires.tzinfo is None:
        expires = expires.replace(tzinfo=timezone.utc)
    if not expires or expires < datetime.now(timezone.utc) or not tokens_match(payload.code.strip(), user.verification_token):
        raise _api_error(400, "INVALID_OR_EXPIRED_TOKEN", "Invalid or expired verification code.")

    user.email_verified = True
    user.verification_token = None
    user.verification_token_expires_at = None
    await db.commit()
    await db.refresh(user)
    return ApiResponse(data=_tokens(user))


@router.post("/resend-verification", response_model=ApiResponse[dict])
@limiter.limit(_AUTH_LIMIT)
async def resend_verification(request: Request, payload: ResendVerificationRequest, db: AsyncSession = Depends(get_db)):
    _require_email_delivery()
    email = payload.email.lower().strip()
    res = await db.execute(select(User).where(User.email == email))
    user = res.scalar_one_or_none()
    if user and not user.email_verified:
        otp = await _issue_new_otp(user)
        await db.commit()
        try:
            await send_verification_email(email, otp)
        except EmailDeliveryError:
            pass
    return ApiResponse(data={"message": "If that account exists and is unverified, a new code was sent."})


@router.post("/login", response_model=ApiResponse[TokenResponse])
@limiter.limit(_AUTH_LIMIT)
async def login(request: Request, payload: LoginRequest, db: AsyncSession = Depends(get_db)):
    email = payload.email.lower().strip()
    res = await db.execute(select(User).where(User.email == email))
    user = res.scalar_one_or_none()
    if not user or not verify_password(payload.password, user.hashed_password):
        raise _api_error(401, "INVALID_CREDENTIALS", "Email or password is incorrect.")
    if not user.email_verified:
        raise _api_error(
            403,
            "EMAIL_NOT_VERIFIED",
            "Please verify your email before signing in. You can request a new code.",
        )
    return ApiResponse(data=_tokens(user))


@router.post("/refresh", response_model=ApiResponse[TokenResponse])
async def refresh_tokens(payload: RefreshRequest, db: AsyncSession = Depends(get_db)):
    claims = decode_token(payload.refresh_token, expected_type="refresh")
    res = await db.execute(select(User).where(User.id == claims.get("sub")))
    user = res.scalar_one_or_none()
    if not user:
        raise _api_error(401, "USER_NOT_FOUND", "User account no longer exists.")
    if not user.email_verified:
        raise _api_error(403, "EMAIL_NOT_VERIFIED", "Please verify your email before signing in.")
    return ApiResponse(data=_tokens(user))


@router.post("/request-password-reset", response_model=ApiResponse[dict])
@limiter.limit(_AUTH_LIMIT)
async def request_password_reset(request: Request, payload: PasswordResetRequest, db: AsyncSession = Depends(get_db)):
    _require_email_delivery()
    email = payload.email.lower().strip()
    res = await db.execute(select(User).where(User.email == email))
    user = res.scalar_one_or_none()
    if user:
        token = generate_otp() + generate_otp() + generate_otp()
        user.reset_token = hash_sensitive_token(token)
        user.reset_token_expires_at = datetime.now(timezone.utc) + timedelta(minutes=RESET_EXPIRE_MINUTES)
        await db.commit()
        try:
            await send_password_reset_email(email, token)
        except EmailDeliveryError:
            pass
    return ApiResponse(data={"message": "If that account exists, a reset email was sent."})


@router.post("/reset-password", response_model=ApiResponse[dict])
@limiter.limit(_AUTH_LIMIT)
async def reset_password(request: Request, payload: PasswordResetConfirm, db: AsyncSession = Depends(get_db)):
    token_hash = hash_sensitive_token(payload.token.strip())
    res = await db.execute(select(User).where(User.reset_token == token_hash))
    user = res.scalar_one_or_none()
    expires = user.reset_token_expires_at if user else None
    if expires and expires.tzinfo is None:
        expires = expires.replace(tzinfo=timezone.utc)
    if not user or not expires or expires < datetime.now(timezone.utc):
        raise _api_error(400, "INVALID_OR_EXPIRED_TOKEN", "This reset link is invalid or has expired.")
    user.hashed_password = hash_password(payload.new_password)
    user.reset_token = None
    user.reset_token_expires_at = None
    await db.commit()
    return ApiResponse(data={"message": "Password updated. You can sign in now."})


@router.get("/me", response_model=ApiResponse[UserProfile])
async def get_my_profile(current_user: User = Depends(get_current_user)):
    return ApiResponse(
        data=UserProfile(
            id=current_user.id,
            email=current_user.email,
            email_verified=current_user.email_verified,
            created_at=current_user.created_at,
        )
    )
