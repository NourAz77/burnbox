from datetime import UTC, datetime, timedelta

from fastapi import Depends, HTTPException, status

import os
from fastapi.params import Depends
from fastapi.security import OAuth2PasswordBearer
import jwt
from pydantic import BaseModel
from typing_extensions import Annotated

from argon2 import PasswordHasher
from argon2.exceptions import VerifyMismatchError , InvalidHashError
from config import ALGORITHM, SECRET_KEY
from database import SessionDep
from models import Owner 
from sqlmodel import Session
from sqlalchemy import select
from sqlalchemy.orm import Session
from uuid import UUID
from schema import OwnerPublic, TokenData



ph = PasswordHasher()
oauth2_scheme = OAuth2PasswordBearer(tokenUrl="token")


def create_user(email:str,password:str , session : Session) -> OwnerPublic :
    user = Owner()
    user.email=email
    user.password_hash=ph.hash(password)
    session.add(user)
    session.commit()
    session.refresh(user)
    return OwnerPublic(id=user.id, email=user.email)


def get_user_by_email(db: Session, email: str) -> Owner | None:
    
    stmt = select(Owner).where(Owner.email == email)
    
    return db.execute(stmt).scalar_one_or_none()



def login(email:str, password: str , session: SessionDep) ->    OwnerPublic:
    owner = get_user_by_email(session,email)
    

    if owner is None:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Incorrect email or password",
            headers={"WWW-Authenticate": "Bearer"},
        )

    try:
        ph.verify(owner.password_hash, password)
    except (VerifyMismatchError, InvalidHashError):
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Incorrect email or password",
            headers={"WWW-Authenticate": "Bearer"},
        )
    if ph.check_needs_rehash(owner.password_hash):
        owner.password_hash = ph.hash(password)   
        session.commit()
    return OwnerPublic(id=owner.id, email=owner.email)
 
 



def create_access_token(data: dict, expires_delta: timedelta | None = None):
    to_encode = data.copy()
    if expires_delta:
        expire = datetime.now(UTC) + expires_delta
    else:
        expire = datetime.now(UTC) + timedelta(minutes=15)
    to_encode.update({"exp": expire})
    encoded_jwt = jwt.encode(to_encode, SECRET_KEY, algorithm=ALGORITHM)
    return encoded_jwt


async def get_current_user(token: Annotated[str, Depends(oauth2_scheme)], session: SessionDep)->OwnerPublic:
    credentials_exception = HTTPException(
        status_code=status.HTTP_401_UNAUTHORIZED,
        detail="Could not validate credentials",
        headers={"WWW-Authenticate": "Bearer"},
    )
    try:
        payload = jwt.decode(token, SECRET_KEY, algorithms=[ALGORITHM])
        email = payload.get("sub")
        if email is None:
            raise credentials_exception
        token_data = TokenData(email=email)
    except jwt.InvalidTokenError:
        raise credentials_exception
    print('EMAIl',token_data.email)
    user = get_user_by_email(session , email=token_data.email)
    if user is None:
        raise credentials_exception
    return OwnerPublic(id=user.id, email=user.email)


async def get_current_active_user(
    current_user: Annotated[OwnerPublic, Depends(get_current_user)],
):
    # if current_user.disabled:
    #     raise HTTPException(status_code=400, detail="Inactive user")
    return current_user



async def get_current_user_id(current_user: Annotated[OwnerPublic, Depends(get_current_user)]) -> UUID:  
    return current_user.id



