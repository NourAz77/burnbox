from contextlib import asynccontextmanager

from fastapi import FastAPI

from database import create_db_and_tables
from routes import file, owner, target


@asynccontextmanager
async def lifespan(app: FastAPI):
    create_db_and_tables()
    yield


app = FastAPI(lifespan=lifespan)

app.include_router(file.router)
app.include_router(owner.router)
app.include_router(target.router)


@app.get("/health")
def health() -> dict[str, str]:
    return {"status": "ok"}
