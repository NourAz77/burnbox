from typing import Annotated

from fastapi import APIRouter, Depends
from fastapi.security import OAuth2PasswordRequestForm

from database import SessionDep
from models import Owner
from schema import OwnerCreate, OwnerPublic, Token
from services.owner import CurrentUser, create_access_token, create_user, login

router = APIRouter()


# These return an Owner; response_model strips it down to the public fields.
@router.post("/createUser/", response_model=OwnerPublic)
def create_owner(data: OwnerCreate, session: SessionDep) -> Owner:
    return create_user(data.email, data.password, session)


@router.post("/token")
def login_for_access_token(
    session: SessionDep,
    form_data: Annotated[OAuth2PasswordRequestForm, Depends()],
) -> Token:
    # OAuth2 calls the field "username", but we use it for the email.
    owner = login(form_data.username, form_data.password, session)
    return Token(access_token=create_access_token(owner.email), token_type="bearer")


@router.get("/users/me/", response_model=OwnerPublic)
def read_users_me(current_user: CurrentUser) -> Owner:
    return current_user
