from fastapi import APIRouter

from database import SessionDep
from models import Owner
from schema import OwnerCreate, OwnerPublic
from services.owner import CurrentUser, create_user

router = APIRouter()


@router.post("", response_model=OwnerPublic)
def create_owner(data: OwnerCreate, session: SessionDep) -> Owner:
    return create_user(data.email, data.password, session)


@router.get("/me", response_model=OwnerPublic)
def read_users_me(current_user: CurrentUser) -> Owner:
    return current_user
