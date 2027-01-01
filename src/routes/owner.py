from typing import Annotated

from fastapi import APIRouter, Depends, Request
from fastapi.security import OAuth2PasswordRequestForm

from database import SessionDep
from errors import WrongLogin
from models import Owner
from schema import OwnerCreate, OwnerPublic, Token
from services.login_limit import (
    add_failed_login,
    check_login_allowed,
    clear_failed_logins,
)
from services.owner import CurrentUser, create_access_token, create_user, login

router = APIRouter()


@router.post("/createUser/", response_model=OwnerPublic)
def create_owner(data: OwnerCreate, session: SessionDep) -> Owner:
    return create_user(data.email, data.password, session)


@router.post("/token")
def login_for_access_token(
    request: Request,
    session: SessionDep,
    form_data: Annotated[OAuth2PasswordRequestForm, Depends()],
) -> Token:
    ip = request.client.host if request.client else "unknown"
    email = form_data.username
    check_login_allowed(ip, email)
    try:
        owner = login(email, form_data.password, session)
    except WrongLogin:
        add_failed_login(ip, email)
        raise
    clear_failed_logins(ip, email)
    return Token(access_token=create_access_token(owner.email), token_type="bearer")


@router.get("/users/me/", response_model=OwnerPublic)
def read_users_me(current_user: CurrentUser) -> Owner:
    return current_user
