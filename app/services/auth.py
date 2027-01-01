import datetime as dt
import time
from threading import Lock
from typing import Annotated

import jwt
from argon2 import PasswordHasher
from argon2.exceptions import VerifyMismatchError
from fastapi import Depends, HTTPException
from fastapi.security import HTTPAuthorizationCredentials, HTTPBearer
from sqlalchemy import select
from sqlalchemy.orm import Session

from app.config import settings
from app.database import Db
from app.models import User

ALGORITHM = "HS256"
hasher = PasswordHasher()
bearer = HTTPBearer(auto_error=False)

# Checked when the email is unknown, so both cases take the same time.
UNKNOWN_USER_HASH = hasher.hash("no such user")


class LoginLimit:
    """Stops password guessing. Counts failed logins per email, in memory."""

    def __init__(self, failures: int = 10, seconds: int = 15 * 60):
        self.failures = failures
        self.seconds = seconds
        self.failed: dict[str, list[float]] = {}
        self.lock = Lock()

    def _recent(self, email: str) -> list[float]:
        start = time.monotonic() - self.seconds
        return [moment for moment in self.failed.get(email, []) if moment > start]

    def reached(self, email: str) -> bool:
        with self.lock:
            return len(self._recent(email)) >= self.failures

    def add_failure(self, email: str) -> None:
        with self.lock:
            if len(self.failed) > 10_000:
                self.failed = {e: r for e in self.failed if (r := self._recent(e))}
            self.failed[email] = [*self._recent(email), time.monotonic()]

    def clear(self, email: str) -> None:
        with self.lock:
            self.failed.pop(email, None)


login_limit = LoginLimit()


def hash_password(password: str) -> str:
    return hasher.hash(password)


def authenticate(db: Session, email: str, password: str) -> User | None:
    if login_limit.reached(email):
        raise HTTPException(429, "Too many failed logins, try again in 15 minutes")
    user = db.scalar(select(User).where(User.email == email))
    try:
        hasher.verify(user.password_hash if user else UNKNOWN_USER_HASH, password)
    except VerifyMismatchError:
        user = None
    if user is None:
        login_limit.add_failure(email)
    else:
        login_limit.clear(email)
    return user


def create_token(user: User) -> str:
    expires = dt.datetime.now(dt.UTC) + dt.timedelta(hours=settings.token_hours)
    return jwt.encode(
        {"sub": str(user.id), "exp": expires}, settings.secret_key, ALGORITHM
    )


def get_current_user(
    db: Db,
    credentials: Annotated[HTTPAuthorizationCredentials | None, Depends(bearer)],
) -> User:
    user = None
    if credentials:
        try:
            claims = jwt.decode(
                credentials.credentials,
                settings.secret_key,
                algorithms=[ALGORITHM],
                options={"require": ["sub", "exp"]},
            )
            user = db.get(User, int(claims["sub"]))
        except jwt.InvalidTokenError:
            pass
    if user is None:
        raise HTTPException(
            401, "Please log in", headers={"WWW-Authenticate": "Bearer"}
        )
    return user


CurrentUser = Annotated[User, Depends(get_current_user)]
