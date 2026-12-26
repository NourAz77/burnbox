from datetime import UTC, datetime ,timedelta
from uuid import UUID, uuid4

from sqlmodel import DateTime, Field, Relationship, SQLModel

from config import DEFAULT_EXPIRY_HOURS


def now() -> datetime:
    return datetime.now(UTC)
def deadline() -> datetime:
     return datetime.now(UTC)+timedelta(hours=DEFAULT_EXPIRY_HOURS)

class Owner(SQLModel, table=True):
    id: UUID = Field(default_factory=uuid4, primary_key=True)
    email: str = Field(unique=True, index=True)
    password_hash: str

    files: list["File"] = Relationship(back_populates="owner")


class File(SQLModel, table=True):
    id: UUID = Field(default_factory=uuid4, primary_key=True)
    original_name: str
    content_type: str
    size: int
    created_at: datetime = Field(default_factory=now, sa_type=DateTime(timezone=True))
    expires_at: datetime = Field(default_factory=deadline,sa_type=DateTime(timezone=True), index=True)

    owner_id: UUID = Field(foreign_key="owner.id", index=True)
    owner: Owner = Relationship(back_populates="files")
    targets: list["Target"] = Relationship(back_populates="file", cascade_delete=True)
    Content: "FileContent" = Relationship(back_populates="file", cascade_delete=True)
    

class Target(SQLModel, table=True):
    id: UUID = Field(default_factory=uuid4, primary_key=True)
    email: str
    token_hash: str = Field(unique=True, index=True)
    otp_hash: str | None = None
    otp_expires_at: datetime | None = Field(
        default=None, sa_type=DateTime(timezone=True)
    )
    otp_attempts: int = 0
    viewed_at: datetime | None = Field(default=None, sa_type=DateTime(timezone=True))
    downloaded_at: datetime | None = Field(
        default=None, sa_type=DateTime(timezone=True)
    )

    file_id: UUID = Field(foreign_key="file.id", index=True, ondelete="CASCADE")
    file: File = Relationship(back_populates="targets")


class FileContent(SQLModel, table=True):
    file_id: UUID = Field(foreign_key="file.id", ondelete="CASCADE" , primary_key=True)
    data : bytes
    encrypted_key: bytes
    file: File = Relationship(back_populates="Content")
    