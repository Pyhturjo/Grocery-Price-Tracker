import datetime as dt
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


def hash_password(password: str) -> str:
    return hasher.hash(password)


def authenticate(db: Session, email: str, password: str) -> User | None:
    user = db.scalar(select(User).where(User.email == email))
    try:
        hasher.verify(user.password_hash if user else UNKNOWN_USER_HASH, password)
    except VerifyMismatchError:
        return None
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
