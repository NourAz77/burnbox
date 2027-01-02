import os
from dataclasses import dataclass
from datetime import timedelta
from uuid import UUID

from cryptography.hazmat.primitives.ciphers.aead import AESGCM
from fastapi import UploadFile
from sqlmodel import Session, delete, update

from config import MASTER_KEY, MAX_UPLOAD_MB
from errors import (
    CodeRequestedTooSoon,
    FileExpired,
    FileMissing,
    FileTooBig,
    InvalidLink,
    InvalidLinkOrCode,
)
from models import File, FileContent, Target
from services.target import (
    OTP_LIFETIME,
    get_target_by_token,
    otp_matches,
    send_otp,
)
from utils.time import now

NONCE_SIZE = 12
MAX_OTP_ATTEMPTS = 5
OTP_RESEND_DELAY = timedelta(minutes=1)


@dataclass
class DownloadedFile:
    data: bytes
    name: str
    content_type: str


def save_file(file: UploadFile, session: Session, owner_id: UUID) -> File:
    max_size = MAX_UPLOAD_MB * 1024 * 1024
    data = file.file.read(max_size + 1)
    if len(data) > max_size:
        raise FileTooBig
    saved = File(
        owner_id=owner_id,
        original_name=file.filename or "file",
        content_type=file.content_type or "application/octet-stream",
        size=len(data),
    )
    encrypted_data, encrypted_key = file_encrypt(data, saved.id)
    session.add(saved)
    session.add(
        FileContent(file=saved, data=encrypted_data, encrypted_key=encrypted_key)
    )
    session.commit()
    session.refresh(saved)
    return saved


def get_owned_file(file_id: UUID, owner_id: UUID, session: Session) -> File:
    file = session.get(File, file_id)
    if file is None or file.owner_id != owner_id:
        raise FileMissing
    return file


def download_file(
    file_id: UUID, email: str, token: str, otp: str, session: Session
) -> DownloadedFile:
    file = session.get(File, file_id)
    content = session.get(FileContent, file_id)
    if file is None or content is None:
        raise FileMissing
    if now() > file.expires_at:
        raise FileExpired
    target = check_share(file, email, token, otp, session)

    result = DownloadedFile(
        data=file_decrypt(content.data, content.encrypted_key, file_id),
        name=file.original_name,
        content_type=file.content_type,
    )
    use_code(target, session)
    return result


def use_code(target: Target, session: Session) -> None:
    used = session.exec(
        update(Target)
        .where(Target.id == target.id, Target.otp_hash == target.otp_hash)
        .values(otp_hash=None, otp_attempts=0, downloaded_at=now())
    )
    if used.rowcount != 1:
        raise InvalidLinkOrCode
    session.commit()


def request_code(token: str, session: Session) -> None:
    target = get_target_by_token(session, token)
    if target is None:
        raise InvalidLink
    if now() > target.file.expires_at:
        raise FileExpired
    if target.otp_expires_at is not None:
        last_sent = target.otp_expires_at - OTP_LIFETIME
        if now() < last_sent + OTP_RESEND_DELAY:
            raise CodeRequestedTooSoon
    send_otp(target, session)


def check_share(
    file: File, email: str, token: str, otp: str, session: Session
) -> Target:
    target = get_target_by_token(session, token)
    if target is None or target.file_id != file.id or target.email != email:
        raise InvalidLinkOrCode
    if target.otp_attempts >= MAX_OTP_ATTEMPTS:
        raise InvalidLinkOrCode
    if not otp_matches(target, otp):
        target.otp_attempts += 1
        session.commit()
        raise InvalidLinkOrCode
    return target


def encrypt_with_aes(data: bytes, key: bytes, file_id: UUID) -> bytes:
    nonce = os.urandom(NONCE_SIZE)
    return nonce + AESGCM(key).encrypt(nonce, data, file_id.bytes)


def decrypt_with_aes(data: bytes, key: bytes, file_id: UUID) -> bytes:
    nonce, encrypted = data[:NONCE_SIZE], data[NONCE_SIZE:]
    return AESGCM(key).decrypt(nonce, encrypted, file_id.bytes)


def file_encrypt(data: bytes, file_id: UUID) -> tuple[bytes, bytes]:
    data_key = AESGCM.generate_key(bit_length=256)
    return (
        encrypt_with_aes(data, data_key, file_id),
        encrypt_with_aes(data_key, MASTER_KEY, file_id),
    )


def file_decrypt(data: bytes, encrypted_key: bytes, file_id: UUID) -> bytes:
    data_key = decrypt_with_aes(encrypted_key, MASTER_KEY, file_id)
    return decrypt_with_aes(data, data_key, file_id)


def files_clean_up(session: Session) -> None:
    session.exec(delete(File).where(File.expires_at < now()))
    session.commit()
