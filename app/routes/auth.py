from fastapi import APIRouter, HTTPException
from sqlalchemy.exc import IntegrityError

from app.database import Db
from app.models import User
from app.schemas import Login, Signup, Token, UserOut
from app.services.auth import authenticate, create_token, hash_password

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
