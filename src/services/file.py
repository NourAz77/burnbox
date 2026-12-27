
import datetime
import os
from typing import Annotated

from fastapi import  Depends, UploadFile
from config import MASTER_KEY
from models import FileContent , File
from sqlmodel import Session
from uuid import UUID
from cryptography.hazmat.primitives.ciphers.aead import AESGCM

from services.owner import get_current_user_id
from utils.time import now

class FileMissing(Exception):
    pass
class FileExpired(Exception):
    pass
class Unauthorized(Exception):
    pass
def save_file(file:UploadFile , session : Session , currentUserId : UUID  )-> File:
    f = File()
    fc = FileContent()
    f.owner_id=currentUserId
    fc.file=f
    data = file.file.read()
    encrypt_result=file_encrypt(data,f.id)
    fc.data=encrypt_result["data"]
    fc.encrypted_key=encrypt_result["key"]
    f.original_name = file.filename
    f.content_type = file.content_type
    f.size=file.size
    session.add(f)
    session.add(fc)
    session.commit()
    session.refresh(f)
    return f

def get_file(file_id: UUID, session: Session) -> File | None:
    return session.get(File, file_id)

def download_file(file_id: UUID, session: Session  ) -> dict[bytes,str,str] | None:
    file = session.get(File, file_id)
    fileContent = session.get(FileContent, file_id)
    if file is None:
        raise FileMissing
    if not allow_download(file.expires_at):
        raise FileExpired
    data = file_decrypt(fileContent.data,fileContent.encrypted_key,file_id)
    return {"data":data , "file_name"  : file.original_name , "type" : file.content_type} 


def encrypt_with_aes(input: bytes, enc_key: bytes,file_id: UUID = None)->bytes:
    nonce = os.urandom(12)
    cipher = AESGCM(enc_key)
    encrypted = cipher.encrypt(nonce, input, file_id.bytes)
    return nonce+encrypted

def decrypt_with_aes(input: bytes, enc_key: bytes,file_id: UUID = None)->bytes:
    split=12
    nonce = input[:split]
    encrypted = input[split:]
    cipher = AESGCM(enc_key)
    decrypted = cipher.decrypt(nonce, encrypted, file_id.bytes)
    return decrypted


def file_encrypt(file:bytes,file_id: UUID) -> dict[bytes,bytes]:
    data_key = AESGCM.generate_key(bit_length=256)   
    encrypted_data=encrypt_with_aes(file,data_key,file_id)
    encrypted_key=encrypt_with_aes(data_key,MASTER_KEY,file_id)
    return {"data" : encrypted_data , "key" : encrypted_key}

def file_decrypt(file:bytes,encrypted_key:bytes,file_id: UUID) -> bytes:
    encryption_key=decrypt_with_aes(encrypted_key,MASTER_KEY,file_id)
    data=decrypt_with_aes(file,encryption_key,file_id)
    
    return data

def allow_download(expiration:datetime) -> bool:
    if now() > expiration : 
        return False
    return True