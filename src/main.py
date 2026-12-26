from contextlib import asynccontextmanager
from urllib.parse import quote
from uuid import UUID

from fastapi import FastAPI, HTTPException, UploadFile , Response 


from database import SessionDep, create_db_and_tables
from services.file import FileMissing, download_file, get_file, save_file


@asynccontextmanager
async def lifespan(app: FastAPI):
    create_db_and_tables()
    yield


app = FastAPI(lifespan=lifespan)


@app.get("/health")
def health() -> dict[str, str]:
    return {"status": "ok"}


@app.post("/uploadfile/")
def create_upload_file(file: UploadFile, session: SessionDep):
    return save_file(file=file, session=session)
@app.get("/files/{file_id}")
def read_file(file_id: str, session: SessionDep):
    return get_file(file_id=UUID(file_id), session=session)

@app.get("/filesDownload/{file_id}")
def download(file_id: str, session: SessionDep ):
    try:
        res =  download_file( file_id=UUID(file_id), session=session)
    except FileMissing:
        raise HTTPException(status_code=404, detail="File not found")
    file_name = quote(res["file_name"])
    return Response(
        content=res["data"],
        media_type=res["type"],
        headers={"Content-Disposition": f"attachment; filename*=UTF-8''{file_name}"},
    )

