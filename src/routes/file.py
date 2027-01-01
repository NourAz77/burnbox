from urllib.parse import quote
from uuid import UUID

from fastapi import APIRouter, HTTPException, Response, UploadFile

from database import SessionDep
from models import File
from schema import DownloadParams
from services.file import (
    FileExpired,
    FileMissing,
    Unauthorized,
    download_file,
    get_owned_file,
    save_file,
)
from services.owner import CurrentUserId

router = APIRouter()


@router.post("/uploadfile/")
def create_upload_file(
    file: UploadFile, session: SessionDep, current_user_id: CurrentUserId
) -> File:
    return save_file(file, session, current_user_id)


@router.get("/files/{file_id}")
def read_file(
    file_id: UUID, session: SessionDep, current_user_id: CurrentUserId
) -> File:
    try:
        return get_owned_file(file_id, current_user_id, session)
    except FileMissing as err:
        raise HTTPException(status_code=404, detail="File not found") from err


@router.post("/filesDownload/{file_id}")
def download(file_id: UUID, params: DownloadParams, session: SessionDep) -> Response:
    try:
        file = download_file(file_id, params.email, params.token, params.otp, session)
    except FileMissing as err:
        raise HTTPException(status_code=404, detail="File not found") from err
    except FileExpired as err:
        raise HTTPException(status_code=410, detail="File has expired") from err
    except Unauthorized as err:
        raise HTTPException(status_code=403, detail="Invalid link or code") from err
    return Response(
        content=file.data,
        media_type=file.content_type,
        headers={
            "Content-Disposition": f"attachment; filename*=UTF-8''{quote(file.name)}"
        },
    )
