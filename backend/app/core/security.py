import uuid
from datetime import datetime, timedelta, timezone

from jose import JWTError, jwt

from app.config import settings
from app.core.exceptions import UnauthorizedError


def create_access_token(
    user_id: uuid.UUID,
    org_id: uuid.UUID | None = None,
    role: str | None = None,
) -> str:
    expire = datetime.now(timezone.utc) + timedelta(minutes=settings.jwt_access_token_expire_minutes)
    payload = {
        "sub": str(user_id),
        "exp": expire,
        "type": "access",
    }
    if org_id:
        payload["org_id"] = str(org_id)
    if role:
        payload["role"] = role
    return jwt.encode(payload, settings.jwt_secret_key, algorithm=settings.jwt_algorithm)


def create_refresh_token(user_id: uuid.UUID) -> str:
    expire = datetime.now(timezone.utc) + timedelta(days=settings.jwt_refresh_token_expire_days)
    payload = {
        "sub": str(user_id),
        "exp": expire,
        "type": "refresh",
    }
    return jwt.encode(payload, settings.jwt_secret_key, algorithm=settings.jwt_algorithm)


def create_magic_link_token(email: str) -> str:
    expire = datetime.now(timezone.utc) + timedelta(minutes=settings.magic_link_expire_minutes)
    payload = {
        "sub": email,
        "exp": expire,
        "type": "magic_link",
    }
    return jwt.encode(payload, settings.magic_link_secret, algorithm=settings.jwt_algorithm)


def verify_magic_link_token(token: str) -> str:
    try:
        payload = jwt.decode(token, settings.magic_link_secret, algorithms=[settings.jwt_algorithm])
        if payload.get("type") != "magic_link":
            raise UnauthorizedError("Invalid token type")
        email: str = payload.get("sub")
        if email is None:
            raise UnauthorizedError("Invalid token")
        return email
    except JWTError:
        raise UnauthorizedError("Invalid or expired magic link")


def verify_access_token(token: str) -> dict:
    try:
        payload = jwt.decode(
            token, settings.jwt_secret_key, algorithms=[settings.jwt_algorithm]
        )
        if payload.get("type") != "access":
            raise UnauthorizedError("Invalid token type")
        user_id = payload.get("sub")
        if user_id is None:
            raise UnauthorizedError("Invalid token")
        return payload
    except JWTError:
        raise UnauthorizedError("Invalid or expired token")


def verify_refresh_token(token: str) -> str:
    try:
        payload = jwt.decode(
            token, settings.jwt_secret_key, algorithms=[settings.jwt_algorithm]
        )
        if payload.get("type") != "refresh":
            raise UnauthorizedError("Invalid token type")
        user_id = payload.get("sub")
        if user_id is None:
            raise UnauthorizedError("Invalid token")
        return user_id
    except JWTError:
        raise UnauthorizedError("Invalid or expired refresh token")
