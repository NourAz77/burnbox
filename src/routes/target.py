from uuid import UUID

from fastapi import APIRouter

from database import SessionDep
from schema import AddTarget, ReturnTarget
from services.file import get_owned_file
from services.owner import CurrentUserId
from services.target import add_target

router = APIRouter()


@router.post("/{file_id}/targets")
def create_target(
    file_id: UUID,
    data: AddTarget,
    session: SessionDep,
    current_user_id: CurrentUserId,
) -> ReturnTarget:
    file = get_owned_file(file_id, current_user_id, session)
    return add_target(data.email, file.id, session)
