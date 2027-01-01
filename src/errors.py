from typing import ClassVar

from fastapi import Request
from fastapi.responses import JSONResponse

from config import MAX_UPLOAD_MB


class AppError(Exception):
    status_code = 500
    detail = "Something went wrong"
    headers: ClassVar[dict[str, str] | None] = None


class NotLoggedIn(AppError):
    status_code = 401
    detail = "Could not validate credentials"
    headers: ClassVar[dict[str, str] | None] = {"WWW-Authenticate": "Bearer"}


class WrongLogin(NotLoggedIn):
    detail = "Incorrect email or password"


class TooManyLogins(AppError):
    status_code = 429
    detail = "Too many failed logins, try again in 15 minutes"


class EmailTaken(AppError):
    status_code = 409
    detail = "Email already registered"


class FileMissing(AppError):
    status_code = 404
    detail = "File not found"


class FileExpired(AppError):
    status_code = 410
    detail = "File has expired"


class FileTooBig(AppError):
    status_code = 413
    detail = f"File is bigger than {MAX_UPLOAD_MB} MB"


class InvalidLink(AppError):
    status_code = 403
    detail = "Invalid link"


class InvalidLinkOrCode(AppError):
    status_code = 403
    detail = "Invalid link or code"


class CodeRequestedTooSoon(AppError):
    status_code = 429
    detail = "Wait a minute before asking for a new code"


class MailFailed(AppError):
    status_code = 502
    detail = "Could not send email"


def handle_app_error(_request: Request, error: AppError) -> JSONResponse:
    return JSONResponse(
        status_code=error.status_code,
        content={"detail": error.detail},
        headers=error.headers,
    )
