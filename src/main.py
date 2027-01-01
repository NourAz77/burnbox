from contextlib import asynccontextmanager

from fastapi import FastAPI

from cleanup import scheduler
from database import create_db_and_tables
from errors import AppError, handle_app_error
from routes import auth, file, owner, target


@asynccontextmanager
async def lifespan(app: FastAPI):
    create_db_and_tables()
    scheduler.start()
    yield
    scheduler.shutdown()


app = FastAPI(lifespan=lifespan)

app.add_exception_handler(AppError, handle_app_error)

app.include_router(auth.router)
app.include_router(owner.router, prefix="/users")
app.include_router(file.router, prefix="/files")
app.include_router(target.router, prefix="/files")


@app.get("/health")
def health() -> dict[str, str]:
    return {"status": "ok"}
