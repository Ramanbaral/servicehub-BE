from datetime import datetime, timedelta, timezone
from typing import Any
from uuid import UUID

import jwt
from jwt import ExpiredSignatureError, InvalidTokenError
from pwdlib import PasswordHash

from app.core.config import settings
from app.core.exceptions import TokenValidationError

password_hash = PasswordHash.recommended()

# Used when a login email does not exist to reduce user-enumeration timing differences.
DUMMY_PASSWORD_HASH = password_hash.hash("servicehub-dummy-password")


def hash_password(plain_password: str) -> str:
    """Hash a plain-text password using Argon2."""
    return password_hash.hash(plain_password)


def verify_password(plain_password: str, hashed_password: str) -> bool:
    """Verify a plain-text password against a stored password hash."""
    return password_hash.verify(plain_password, hashed_password)


def create_access_token(
    data: dict[str, Any],
    expires_delta: timedelta | None = None,
) -> str:
    """Create a signed JWT containing sub, role, iat, and exp claims."""
    to_encode = data.copy()
    if "sub" in to_encode and isinstance(to_encode["sub"], UUID):
        to_encode["sub"] = str(to_encode["sub"])
    if "role" in to_encode and hasattr(to_encode["role"], "value"):
        to_encode["role"] = to_encode["role"].value

    now = datetime.now(timezone.utc)
    expire = now + (
        expires_delta
        if expires_delta is not None
        else timedelta(minutes=settings.access_token_expire_minutes)
    )

    to_encode.update({"iat": now, "exp": expire})
    return jwt.encode(
        to_encode,
        settings.secret_key,
        algorithm=settings.algorithm,
    )


def decode_access_token(token: str) -> dict[str, Any]:
    """Validate JWT signature, expiration, and required claims, returning payload."""
    try:
        payload: dict[str, Any] = jwt.decode(
            token,
            settings.secret_key,
            algorithms=[settings.algorithm],
            options={"require": ["sub", "exp", "iat"]},
        )
    except ExpiredSignatureError as exc:
        raise TokenValidationError("Authentication token has expired") from exc
    except InvalidTokenError as exc:
        raise TokenValidationError("Invalid authentication token") from exc

    if not payload.get("sub"):
        raise TokenValidationError("Authentication token missing subject")

    return payload
