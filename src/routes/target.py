from fastapi import APIRouter, HTTPException

from database import SessionDep
from schema import AddTarget, ReturnTarget
from services.file import FileMissing, get_owned_file
from services.owner import CurrentUserId
from services.target import add_target

router = APIRouter()


@router.post("/addTarget/")
def create_target(
    data: AddTarget, session: SessionDep, current_user_id: CurrentUserId
) -> ReturnTarget:
    try:
        file = get_owned_file(data.file_id, current_user_id, session)
    except FileMissing as err:
        raise HTTPException(status_code=404, detail="File not found") from err
    return add_target(data.email, file.id, session)
