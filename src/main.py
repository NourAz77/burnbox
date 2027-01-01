from contextlib import asynccontextmanager

from fastapi import FastAPI

from cleanup import scheduler
from database import create_db_and_tables
from errors import AppError, handle_app_error
from routes import file, owner, target


@asynccontextmanager
async def lifespan(app: FastAPI):
    create_db_and_tables()
    scheduler.start()
    yield
    scheduler.shutdown()


app = FastAPI(lifespan=lifespan)

app.add_exception_handler(AppError, handle_app_error)

app.include_router(file.router)
app.include_router(owner.router)
app.include_router(target.router)


@app.get("/health")
def health() -> dict[str, str]:
    return {"status": "ok"}
