"""Utility functions for auth and encryption."""

from datetime import datetime, timedelta
from typing import Optional
from jose import JWTError, jwt
import bcrypt
from app.auth.passwords import MAX_PASSWORD_BYTES
from app.config import settings
from app.exceptions import Unauthorized


def hash_password(password: str) -> str:
    """Hash a password using bcrypt (cost from BCRYPT_ROUNDS)."""
    salt = bcrypt.gensalt(rounds=settings.bcrypt_rounds)
    return bcrypt.hashpw(password.encode(), salt).decode()


def verify_password(password: str, hashed_password: str) -> bool:
    """Verify a password against its bcrypt hash.

    bcrypt reads only the first 72 bytes, so a longer password never matches.
    It is still checked, so that it costs the same time as any other.
    """
    encoded = password.encode()
    matches = bcrypt.checkpw(encoded[:MAX_PASSWORD_BYTES], hashed_password.encode())
    return matches and len(encoded) <= MAX_PASSWORD_BYTES


def create_access_token(
    user_id: str,
    email: str,
    role: str,
    expires_delta: Optional[timedelta] = None,
) -> str:
    """Create a JWT access token."""
    if expires_delta is None:
        expires_delta = timedelta(hours=settings.jwt_expiry_hours)

    expire = datetime.utcnow() + expires_delta
    payload = {
        "sub": user_id,
        "email": email,
        "role": role,
        "exp": expire,
        "iat": datetime.utcnow(),
    }

    token = jwt.encode(
        payload,
        settings.secret_key,
        algorithm=settings.jwt_algorithm,
    )
    return token


def decode_token(token: str) -> str:
    """Return the user id from a token that is signed, unexpired and complete."""
    try:
        payload = jwt.decode(
            token,
            settings.secret_key,
            algorithms=[settings.jwt_algorithm],
            options={"require_exp": True, "require_sub": True},
        )
    # RecursionError: deeply nested JSON in a token nobody has verified yet
    except (JWTError, RecursionError):
        raise Unauthorized("Invalid or expired token")
    return payload["sub"]
