from typing import Annotated
from urllib.parse import quote
from uuid import UUID

from fastapi import APIRouter, Depends, HTTPException, Response, UploadFile

from database import SessionDep
from services.file import FileMissing, download_file, get_file, save_file
from services.owner import get_current_user_id

router = APIRouter()


@router.post("/uploadfile/")
def create_upload_file(
    file: UploadFile,
    session: SessionDep,
    CurrentUserId: Annotated[UUID, Depends(get_current_user_id)],
):
    return save_file(file=file, session=session, currentUserId=CurrentUserId)


@router.get("/files/{file_id}")
def read_file(file_id: str, session: SessionDep):
    return get_file(file_id=UUID(file_id), session=session)


@router.get("/filesDownload/{file_id}")
def download(file_id: str, session: SessionDep):
    try:
        res = download_file(file_id=UUID(file_id), session=session)
    except FileMissing:
        raise HTTPException(status_code=404, detail="File not found")
    file_name = quote(res["file_name"])
    return Response(
        content=res["data"],
        media_type=res["type"],
        headers={"Content-Disposition": f"attachment; filename*=UTF-8''{file_name}"},
    )
