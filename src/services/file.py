import os
from dataclasses import dataclass
from uuid import UUID

from cryptography.hazmat.primitives.ciphers.aead import AESGCM
from fastapi import UploadFile
from sqlmodel import Session

from config import MASTER_KEY
from models import File, FileContent, Target
from services.target import get_target_by_token, otp_matches
from utils.time import now

NONCE_SIZE = 12
MAX_OTP_ATTEMPTS = 5


class FileMissing(Exception):
    pass


class FileExpired(Exception):
    pass


class Unauthorized(Exception):
    pass


@dataclass
class DownloadedFile:
    data: bytes
    name: str
    content_type: str


def save_file(file: UploadFile, session: Session, owner_id: UUID) -> File:
    data = file.file.read()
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
    # Same error in both cases, so we don't reveal that someone else's file exists.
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
    target.otp_attempts = 0
    target.downloaded_at = now()
    session.commit()
    return result


def check_share(
    file: File, email: str, token: str, otp: str, session: Session
) -> Target:
    target = get_target_by_token(session, token)
    if target is None or target.file_id != file.id or target.email != email:
        raise Unauthorized
    if target.otp_attempts >= MAX_OTP_ATTEMPTS:
        raise Unauthorized
    if not otp_matches(target, otp):
        target.otp_attempts += 1
        session.commit()
        raise Unauthorized
    return target


def encrypt_with_aes(data: bytes, key: bytes, file_id: UUID) -> bytes:
    nonce = os.urandom(NONCE_SIZE)
    return nonce + AESGCM(key).encrypt(nonce, data, file_id.bytes)


def decrypt_with_aes(data: bytes, key: bytes, file_id: UUID) -> bytes:
    nonce, encrypted = data[:NONCE_SIZE], data[NONCE_SIZE:]
    return AESGCM(key).decrypt(nonce, encrypted, file_id.bytes)


def file_encrypt(data: bytes, file_id: UUID) -> tuple[bytes, bytes]:
    """Return the encrypted data and the encrypted key that unlocks it."""
    data_key = AESGCM.generate_key(bit_length=256)
    return (
        encrypt_with_aes(data, data_key, file_id),
        encrypt_with_aes(data_key, MASTER_KEY, file_id),
    )


def file_decrypt(data: bytes, encrypted_key: bytes, file_id: UUID) -> bytes:
    data_key = decrypt_with_aes(encrypted_key, MASTER_KEY, file_id)
    return decrypt_with_aes(data, data_key, file_id)
