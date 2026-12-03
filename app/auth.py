"""JWT authentication: log in once, get a signed token, send it on every request."""
import secrets
from datetime import datetime, timedelta, timezone

import jwt
from fastapi import Depends, HTTPException, status
from fastapi.security import OAuth2PasswordBearer

from app.config import (API_PASSWORD, API_USERNAME, JWT_ALGORITHM,
                        JWT_EXPIRE_MINUTES, JWT_SECRET)

# Tells Swagger UI (/docs) where to log in, and extracts "Authorization: Bearer <token>"
oauth2_scheme = OAuth2PasswordBearer(tokenUrl="/auth/token")


def authenticate(username: str, password: str) -> bool:
    # compare_digest avoids timing attacks when comparing secrets
    return (secrets.compare_digest(username, API_USERNAME)
            and secrets.compare_digest(password, API_PASSWORD))


def create_access_token(username: str) -> str:
    now = datetime.now(timezone.utc)
    payload = {"sub": username, "iat": now,
               "exp": now + timedelta(minutes=JWT_EXPIRE_MINUTES)}
    return jwt.encode(payload, JWT_SECRET, algorithm=JWT_ALGORITHM)


def get_current_user(token: str = Depends(oauth2_scheme)) -> str:
    """Dependency: validates the token (signature + expiry) or returns 401."""
    credentials_error = HTTPException(
        status_code=status.HTTP_401_UNAUTHORIZED,
        detail="Invalid or expired token",
        headers={"WWW-Authenticate": "Bearer"},
    )
    try:
        payload = jwt.decode(token, JWT_SECRET, algorithms=[JWT_ALGORITHM])
    except jwt.PyJWTError:
        raise credentials_error
    username = payload.get("sub")
    if not username:
        raise credentials_error
    return username
