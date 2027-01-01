from uuid import UUID

from pydantic import BaseModel, EmailStr, Field


class Token(BaseModel):
    access_token: str
    token_type: str


class OwnerPublic(BaseModel):
    id: UUID
    email: EmailStr


class OwnerCreate(BaseModel):
    email: EmailStr
    password: str = Field(min_length=8, max_length=128)


class AddTarget(BaseModel):
    email: EmailStr
    file_id: UUID


class ReturnTarget(BaseModel):
    url: str


class RequestCode(BaseModel):
    token: str


class DownloadParams(BaseModel):
    token: str
    otp: str
    email: EmailStr
