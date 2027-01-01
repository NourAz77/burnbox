from datetime import timedelta
from typing import Annotated
from uuid import UUID

import jwt
from argon2 import PasswordHasher
from argon2.exceptions import InvalidHashError, VerifyMismatchError
from fastapi import Depends, HTTPException, status
from fastapi.security import OAuth2PasswordBearer
from sqlalchemy.exc import IntegrityError
from sqlmodel import Session, select

from config import ACCESS_TOKEN_EXPIRE_MINUTES, ALGORITHM, SECRET_KEY
from database import SessionDep
from models import Owner
from utils.time import now

ph = PasswordHasher()
oauth2_scheme = OAuth2PasswordBearer(tokenUrl="token")


def unauthorized(detail: str) -> HTTPException:
    return HTTPException(
        status_code=status.HTTP_401_UNAUTHORIZED,
        detail=detail,
        headers={"WWW-Authenticate": "Bearer"},
    )


def create_user(email: str, password: str, session: Session) -> Owner:
    owner = Owner(email=email, password_hash=ph.hash(password))
    session.add(owner)
    try:
        session.commit()
    except IntegrityError as err:
        session.rollback()
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT, detail="Email already registered"
        ) from err
    session.refresh(owner)
    return owner


def get_user_by_email(session: Session, email: str) -> Owner | None:
    return session.exec(select(Owner).where(Owner.email == email)).one_or_none()


def login(email: str, password: str, session: Session) -> Owner:
    owner = get_user_by_email(session, email)
    if owner is None:
        raise unauthorized("Incorrect email or password")
    try:
        ph.verify(owner.password_hash, password)
    except (VerifyMismatchError, InvalidHashError) as err:
        raise unauthorized("Incorrect email or password") from err
    if ph.check_needs_rehash(owner.password_hash):
        owner.password_hash = ph.hash(password)
        session.commit()
    return owner


def create_access_token(email: str) -> str:
    expires_at = now() + timedelta(minutes=ACCESS_TOKEN_EXPIRE_MINUTES)
    return jwt.encode({"sub": email, "exp": expires_at}, SECRET_KEY, ALGORITHM)


def get_current_user(
    token: Annotated[str, Depends(oauth2_scheme)], session: SessionDep
) -> Owner:
    try:
        payload = jwt.decode(token, SECRET_KEY, algorithms=[ALGORITHM])
    except jwt.InvalidTokenError as err:
        raise unauthorized("Could not validate credentials") from err
    email = payload.get("sub")
    owner = get_user_by_email(session, email) if email else None
    if owner is None:
        raise unauthorized("Could not validate credentials")
    return owner


CurrentUser = Annotated[Owner, Depends(get_current_user)]


def get_current_user_id(current_user: CurrentUser) -> UUID:
    return current_user.id


CurrentUserId = Annotated[UUID, Depends(get_current_user_id)]
