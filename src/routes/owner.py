from datetime import timedelta
from typing import Annotated

from fastapi import APIRouter, Depends, HTTPException, status
from fastapi.security import OAuth2PasswordRequestForm

from config import ACCESS_TOKEN_EXPIRE_MINUTES
from database import SessionDep
from schema import OwnerCreate, OwnerPublic, Token
from services.owner import (
    create_access_token,
    create_user,
    get_current_active_user,
    login,
)

router = APIRouter()


@router.post("/createUser/")
def create_owner(data: OwnerCreate, session: SessionDep) -> OwnerPublic:
    return create_user(data.email, data.password, session)


@router.post("/token")
async def login_for_access_token(
    session: SessionDep,
    form_data: Annotated[OAuth2PasswordRequestForm, Depends()],
) -> Token:
    user = login(form_data.username, form_data.password, session)
    if not user:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Incorrect username or password",
            headers={"WWW-Authenticate": "Bearer"},
        )
    access_token_expires = timedelta(minutes=ACCESS_TOKEN_EXPIRE_MINUTES)
    access_token = create_access_token(
        data={"sub": user.email}, expires_delta=access_token_expires
    )
    return Token(access_token=access_token, token_type="bearer")


@router.get("/users/me/")
async def read_users_me(
    current_user: Annotated[OwnerPublic, Depends(get_current_active_user)],
) -> OwnerPublic:
    return current_user


@router.get("/users/me/items/")
async def read_own_items(
    current_user: Annotated[OwnerPublic, Depends(get_current_active_user)],
):
    return [{"item_id": "Foo", "owner": current_user.email}]
