from uuid import UUID

from pydantic import BaseModel, EmailStr


class Token(BaseModel):
    access_token: str
    token_type: str


class OwnerPublic(BaseModel):
    id: UUID
    email: EmailStr


class OwnerCreate(BaseModel):
    email: EmailStr
    password: str


class AddTarget(BaseModel):
    email: EmailStr
    file_id: UUID


class ReturnTarget(BaseModel):
    url: str
    otp: str


class DownloadParams(BaseModel):
    token: str
    otp: str
    email: EmailStr
