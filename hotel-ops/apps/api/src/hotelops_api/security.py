from __future__ import annotations

import os
from datetime import UTC, datetime, timedelta
from typing import Any

import bcrypt
import jwt
from fastapi import Depends, HTTPException, status
from fastapi.security import HTTPAuthorizationCredentials, HTTPBearer

from hotelops_api.domain import PropertyId, Role, UserId
from hotelops_api.store import User, store

JWT_SECRET = os.environ.get(
    "HOTELOPS_JWT_SECRET",
    "hotelops-dev-secret-change-me-32b!",
)
JWT_ALG = "HS256"
ACCESS_TTL = timedelta(minutes=30)
REFRESH_TTL = timedelta(days=7)

bearer_scheme = HTTPBearer(auto_error=False)


def hash_password(password: str) -> str:
    rounds = int(os.environ.get("HOTELOPS_BCRYPT_ROUNDS", "4"))
    return bcrypt.hashpw(password.encode(), bcrypt.gensalt(rounds=rounds)).decode()


def verify_password(password: str, password_hash: str) -> bool:
    return bcrypt.checkpw(password.encode(), password_hash.encode())


def issue_access_token(user: User, property_id: PropertyId) -> str:
    now = datetime.now(UTC)
    payload = {
        "sub": user.id,
        "email": user.email,
        "role": user.role.value,
        "property_id": property_id,
        "typ": "access",
        "iat": now,
        "exp": now + ACCESS_TTL,
    }
    return jwt.encode(payload, JWT_SECRET, algorithm=JWT_ALG)


def issue_refresh_token(user: User) -> str:
    now = datetime.now(UTC)
    payload = {
        "sub": user.id,
        "typ": "refresh",
        "iat": now,
        "exp": now + REFRESH_TTL,
    }
    token = jwt.encode(payload, JWT_SECRET, algorithm=JWT_ALG)
    store.refresh_tokens[token] = user.id
    return token


def decode_token(token: str) -> dict[str, Any]:
    try:
        return jwt.decode(token, JWT_SECRET, algorithms=[JWT_ALG])
    except jwt.PyJWTError as exc:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="invalid token",
        ) from exc


def require_user(
    credentials: HTTPAuthorizationCredentials | None = Depends(bearer_scheme),
) -> User:
    if credentials is None or credentials.scheme.lower() != "bearer":
        raise HTTPException(status_code=status.HTTP_401_UNAUTHORIZED, detail="missing bearer token")
    payload = decode_token(credentials.credentials)
    if payload.get("typ") != "access":
        raise HTTPException(status_code=status.HTTP_401_UNAUTHORIZED, detail="access token required")
    user = store.get_user(UserId(str(payload["sub"])))
    if user is None:
        raise HTTPException(status_code=status.HTTP_401_UNAUTHORIZED, detail="user not found")
    return user


def require_property_id(
    credentials: HTTPAuthorizationCredentials | None = Depends(bearer_scheme),
    user: User = Depends(require_user),
) -> PropertyId:
    if credentials is None:
        raise HTTPException(status_code=status.HTTP_401_UNAUTHORIZED, detail="missing bearer token")
    payload = decode_token(credentials.credentials)
    property_id = PropertyId(str(payload.get("property_id", "")))
    if property_id not in user.property_ids:
        raise HTTPException(status_code=status.HTTP_403_FORBIDDEN, detail="property not allowed")
    return property_id


def require_roles(*roles: Role):
    allowed = set(roles)

    def _guard(user: User = Depends(require_user)) -> User:
        if user.role not in allowed:
            raise HTTPException(status_code=status.HTTP_403_FORBIDDEN, detail="role not allowed")
        return user

    return _guard
