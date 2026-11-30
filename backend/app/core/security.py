import hmac
import hashlib
from datetime import datetime, timedelta, timezone
from typing import Any, Dict, Optional

import jwt
from fastapi import HTTPException, status
from fastapi.security import HTTPBearer
from passlib.context import CryptContext

from app.core.config import settings

security_scheme = HTTPBearer(auto_error=False)

pwd_context = CryptContext(schemes=["bcrypt"], deprecated="auto")

ALGORITHM = "HS256"
ACCESS_TOKEN_EXPIRE_MINUTES = 30
REFRESH_TOKEN_EXPIRE_DAYS = 14
VERIFICATION_EXPIRE_MINUTES = 30
RESET_EXPIRE_MINUTES = 60


def hash_password(password: str) -> str:
    return pwd_context.hash(password[:72])


def verify_password(plain: str, hashed: str) -> bool:
    try:
        return pwd_context.verify(plain[:72], hashed)
    except Exception:
        return False


def _encode(payload: Dict[str, Any]) -> str:
    return jwt.encode(payload, settings.SECRET_KEY, algorithm=ALGORITHM)


def create_access_token(user_id: str, email: str) -> str:
    now = datetime.now(timezone.utc)
    return _encode(
        {
            "sub": user_id,
            "email": email,
            "type": "access",
            "iat": int(now.timestamp()),
            "exp": now + timedelta(minutes=ACCESS_TOKEN_EXPIRE_MINUTES),
        }
    )


def create_refresh_token(user_id: str, email: str) -> str:
    now = datetime.now(timezone.utc)
    return _encode(
        {
            "sub": user_id,
            "email": email,
            "type": "refresh",
            "iat": int(now.timestamp()),
            "exp": now + timedelta(days=REFRESH_TOKEN_EXPIRE_DAYS),
        }
    )


def hash_sensitive_token(raw: str) -> str:
    """Deterministic HMAC so hashed OTPs/reset tokens can be looked up."""
    return hmac.new(
        settings.SECRET_KEY.encode("utf-8"),
        raw.strip().encode("utf-8"),
        hashlib.sha256,
    ).hexdigest()


def tokens_match(raw: str, stored_hash: Optional[str]) -> bool:
    if not stored_hash:
        return False
    digest = hash_sensitive_token(raw)
    return hmac.compare_digest(digest, stored_hash)


def decode_token(token: str, expected_type: Optional[str] = "access") -> Dict[str, Any]:
    try:
        payload = jwt.decode(token, settings.SECRET_KEY, algorithms=[ALGORITHM])
    except jwt.ExpiredSignatureError:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail={"code": "TOKEN_EXPIRED", "message": "Authentication token has expired."},
        )
    except jwt.PyJWTError:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail={"code": "INVALID_TOKEN", "message": "Invalid authentication token."},
        )
    if expected_type and payload.get("type") != expected_type:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail={"code": "INVALID_TOKEN", "message": "Wrong token type for this request."},
        )
    return payload
