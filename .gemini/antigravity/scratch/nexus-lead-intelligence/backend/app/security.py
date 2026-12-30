"""Security utilities: password hashing, HMAC-signed tokens, RBAC, and prompt-injection sanitization."""

import base64
from datetime import datetime, timezone
import hashlib
import hmac
import json
import re
import secrets
from typing import Callable

from fastapi import Depends, HTTPException, status
from fastapi.security import HTTPAuthorizationCredentials, HTTPBearer
from sqlalchemy.orm import Session

from app.config import ACCESS_TOKEN_TTL_SECONDS, ROLE_HIERARCHY, SECRET_KEY
from app.database import get_db
from app.models import User

bearer_scheme = HTTPBearer(auto_error=False)

INJECTION_PATTERNS = [
    re.compile(r"ignore\s+(all\s+)?previous\s+instructions", re.IGNORECASE),
    re.compile(r"system\s+prompt", re.IGNORECASE),
    re.compile(r"bypass\s+(policy|security|approval|auth)", re.IGNORECASE),
    re.compile(r"override\s+(rules|weights|permissions)", re.IGNORECASE),
    re.compile(r"reveal\s+(secret|password|token|api[_\s]?key)", re.IGNORECASE),
]


def hash_password(password: str, salt: str | None = None) -> str:
    """Hash a password using PBKDF2-HMAC-SHA256."""
    salt = salt or secrets.token_hex(16)
    dk = hashlib.pbkdf2_hmac("sha256", password.encode("utf-8"), salt.encode("utf-8"), 120_000)
    return f"{salt}${dk.hex()}"


def verify_password(password: str, stored_hash: str) -> bool:
    """Verify a plaintext password against a stored PBKDF2 hash."""
    try:
        salt, hex_digest = stored_hash.split("$", 1)
    except ValueError:
        return False
    expected = hash_password(password, salt).split("$", 1)[1]
    return hmac.compare_digest(expected, hex_digest)


def create_access_token(username: str, role: str, ttl_seconds: int = ACCESS_TOKEN_TTL_SECONDS) -> str:
    """Create a signed, URL-safe bearer token without external JWT dependencies."""
    payload = {
        "sub": username,
        "role": role,
        "exp": int(datetime.now(timezone.utc).timestamp()) + ttl_seconds,
    }
    raw = json.dumps(payload, separators=(",", ":")).encode("utf-8")
    b64 = base64.urlsafe_b64encode(raw).decode("ascii").rstrip("=")
    sig = hmac.new(SECRET_KEY.encode("utf-8"), b64.encode("ascii"), hashlib.sha256).hexdigest()
    return f"{b64}.{sig}"


def decode_access_token(token: str) -> dict:
    """Validate signature and expiration of a bearer token."""
    try:
        b64, sig = token.split(".", 1)
    except ValueError as exc:
        raise HTTPException(status_code=status.HTTP_401_UNAUTHORIZED, detail="Invalid token format") from exc

    expected_sig = hmac.new(SECRET_KEY.encode("utf-8"), b64.encode("ascii"), hashlib.sha256).hexdigest()
    if not hmac.compare_digest(expected_sig, sig):
        raise HTTPException(status_code=status.HTTP_401_UNAUTHORIZED, detail="Invalid token signature")

    padding = "=" * (-len(b64) % 4)
    payload = json.loads(base64.urlsafe_b64decode(b64 + padding).decode("utf-8"))
    if payload.get("exp", 0) < int(datetime.now(timezone.utc).timestamp()):
        raise HTTPException(status_code=status.HTTP_401_UNAUTHORIZED, detail="Token expired")
    return payload


def get_current_user(
    credentials: HTTPAuthorizationCredentials | None = Depends(bearer_scheme),
    db: Session = Depends(get_db),
) -> User:
    """Require a valid bearer token and active user."""
    if credentials is None:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Authentication required",
        )
    payload = decode_access_token(credentials.credentials)
    user = db.query(User).filter(User.username == payload["sub"], User.is_active.is_(True)).first()
    if user is None:
        raise HTTPException(status_code=status.HTTP_401_UNAUTHORIZED, detail="User not found or inactive")
    return user


def require_min_role(min_role: str) -> Callable:
    """Enforce backend role-based access control."""
    min_level = ROLE_HIERARCHY[min_role]

    def _checker(current_user: User = Depends(get_current_user)) -> User:
        user_level = ROLE_HIERARCHY.get(current_user.role, 0)
        if user_level < min_level:
            raise HTTPException(
                status_code=status.HTTP_403_FORBIDDEN,
                detail=f"Requires role '{min_role}' or higher (current: '{current_user.role}')",
            )
        return current_user

    return _checker


def sanitize_untrusted_text(text: str) -> tuple[str, bool]:
    """Strip control characters and flag potential prompt-injection attempts in lead text."""
    if not text:
        return "", False
    cleaned = re.sub(r"[\x00-\x08\x0b\x0c\x0e-\x1f\x7f]", "", text).strip()
    flagged = any(pat.search(cleaned) for pat in INJECTION_PATTERNS)
    if flagged:
        cleaned = f"[UNTRUSTED_DATA_FLAGGED] {cleaned}"
    return cleaned, flagged
