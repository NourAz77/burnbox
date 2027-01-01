from typing import Annotated

from fastapi import APIRouter, Depends, Request
from fastapi.security import OAuth2PasswordRequestForm

from database import SessionDep
from errors import WrongLogin
from schema import RequestCode, Token
from services.file import request_code
from services.login_limit import (
    add_failed_login,
    check_login_allowed,
    clear_failed_logins,
)
from services.owner import create_access_token, login

router = APIRouter()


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


@router.post("/codes", status_code=204)
def send_code(data: RequestCode, session: SessionDep) -> None:
    request_code(data.token, session)
