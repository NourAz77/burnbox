import hashlib
import secrets
from datetime import timedelta
from urllib.parse import urlencode
from uuid import UUID

from argon2 import PasswordHasher
from argon2.exceptions import InvalidHashError, VerifyMismatchError
from sqlmodel import Session, select

from config import ORIGIN_URL
from models import Target
from schema import ReturnTarget
from services.mail import send_mail
from utils.time import now

ph = PasswordHasher()

OTP_LIFETIME = timedelta(minutes=10)


def generate_otp() -> str:
    return f"{secrets.randbelow(1_000_000):06d}"


def hash_token(token: str) -> str:
    return hashlib.sha256(token.encode()).hexdigest()


def add_target(email: str, file_id: UUID, session: Session) -> ReturnTarget:
    token = secrets.token_urlsafe(32)
    session.add(Target(email=email, file_id=file_id, token_hash=hash_token(token)))
    query = urlencode({"file_id": file_id, "token": token})
    url = f"{ORIGIN_URL.rstrip('/')}/download?{query}"
    send_mail(email, "A file was shared with you", f"Open this link to get it:\n{url}")
    session.commit()
    return ReturnTarget(url=url)


def send_otp(target: Target, session: Session) -> None:
    otp = generate_otp()
    target.otp_hash = ph.hash(otp)
    target.otp_expires_at = now() + OTP_LIFETIME
    target.otp_attempts = 0
    send_mail(
        target.email,
        "Your download code",
        f"Your code is {otp}. It works once, for 10 minutes.",
    )
    session.commit()


def get_target_by_token(session: Session, token: str) -> Target | None:
    statement = select(Target).where(Target.token_hash == hash_token(token))
    return session.exec(statement).one_or_none()


def otp_matches(target: Target, otp: str) -> bool:
    if target.otp_hash is None or target.otp_expires_at is None:
        return False
    if now() > target.otp_expires_at:
        return False
    try:
        return ph.verify(target.otp_hash, otp)
    except (VerifyMismatchError, InvalidHashError):
        return False
