from fastapi import APIRouter, HTTPException
from sqlalchemy.exc import IntegrityError

from app.database import Db
from app.models import User
from app.schemas import DeleteAccount, Login, Signup, Token, UserOut
from app.services.auth import CurrentUser, authenticate, create_token, hash_password

router = APIRouter(tags=["account"])


@router.post("/signup", status_code=201, response_model=UserOut)
def signup(data: Signup, db: Db):
    user = User(email=data.email, password_hash=hash_password(data.password))
    db.add(user)
    try:
        db.commit()
    except IntegrityError:
        raise HTTPException(409, "This email is already registered") from None
    return user


@router.post("/login", response_model=Token)
def login(data: Login, db: Db):
    user = authenticate(db, data.email, data.password)
    if user is None:
        raise HTTPException(401, "Wrong email or password")
    return Token(access_token=create_token(user))


@router.get("/account", response_model=UserOut)
def account(user: CurrentUser):
    return user


@router.post("/account/delete", status_code=204)
def delete_account(data: DeleteAccount, db: Db, user: CurrentUser):
    """Deletes the user with all their receipts and the prices on them."""
    if authenticate(db, user.email, data.password) is None:
        raise HTTPException(403, "Wrong password")
    db.delete(user)
    db.commit()
