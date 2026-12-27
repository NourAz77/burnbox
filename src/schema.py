from pydantic import BaseModel , EmailStr
from sqlmodel import SQLModel
from uuid import UUID


class Token(BaseModel):
    access_token: str
    token_type: str


class TokenData(BaseModel):
    email: EmailStr | None = None

class OwnerPublic(SQLModel):
    id: UUID
    email: EmailStr
    
class OwnerCreate(BaseModel):
    email: EmailStr
    password: str
