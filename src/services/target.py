import hashlib
import secrets
from urllib.parse import urlencode
from uuid import UUID

from argon2 import PasswordHasher
from argon2.exceptions import InvalidHashError, VerifyMismatchError
from sqlmodel import Session, select

from config import ORIGIN_URL
from models import Target
from schema import ReturnTarget

ph = PasswordHasher()


def generate_otp() -> str:
    return f"{secrets.randbelow(1_000_000):06d}"


def hash_token(token: str) -> str:
    # The token is long and random, so a fast hash is safe. Unlike Argon2, it gives
    # the same result every time, so we can look a target up by it.
    return hashlib.sha256(token.encode()).hexdigest()


def add_target(email: str, file_id: UUID, session: Session) -> ReturnTarget:
    token = secrets.token_urlsafe(32)
    otp = generate_otp()
    session.add(
        Target(
            email=email,
            file_id=file_id,
            token_hash=hash_token(token),
            otp_hash=ph.hash(otp),
        )
    )
    session.commit()
    query = urlencode({"file_id": file_id, "token": token})
    return ReturnTarget(url=f"{ORIGIN_URL.rstrip('/')}/download?{query}", otp=otp)


def get_target_by_token(session: Session, token: str) -> Target | None:
    statement = select(Target).where(Target.token_hash == hash_token(token))
    return session.exec(statement).one_or_none()


def otp_matches(target: Target, otp: str) -> bool:
    if target.otp_hash is None:
        return False
    try:
        return ph.verify(target.otp_hash, otp)
    except (VerifyMismatchError, InvalidHashError):
        return False
