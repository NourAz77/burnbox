from fastapi import APIRouter

from database import SessionDep
from schema import AddTarget, RequestCode, ReturnTarget
from services.file import get_owned_file, request_code
from services.owner import CurrentUserId
from services.target import add_target

router = APIRouter()


@router.post("/addTarget/")
def create_target(
    data: AddTarget, session: SessionDep, current_user_id: CurrentUserId
) -> ReturnTarget:
    file = get_owned_file(data.file_id, current_user_id, session)
    return add_target(data.email, file.id, session)


@router.post("/requestCode/", status_code=204)
def send_code(data: RequestCode, session: SessionDep) -> None:
    request_code(data.token, session)
