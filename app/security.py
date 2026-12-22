import os
from argon2 import PasswordHasher
from argon2.exceptions import VerifyMismatchError, VerificationError
from cryptography.fernet import Fernet, InvalidToken
from flask import current_app

_password_hasher = PasswordHasher()

def hash_password(password: str) -> str:
    return _password_hasher.hash(password)

def verify_password(password_hash: str, password: str) -> bool:
    try:
        return _password_hasher.verify(password_hash, password)
    except (VerifyMismatchError, VerificationError):
        return False

def _fernet():
    key = current_app.config.get("FERNET_KEY", "")
    if not key:
        raise RuntimeError("FERNET_KEY не задан. Сгенерируйте ключ и добавьте его в .env.")
    try:
        return Fernet(key.encode("utf-8"))
    except (ValueError, TypeError) as exc:
        raise RuntimeError("FERNET_KEY имеет неверный формат.") from exc

def encrypt_value(value):
    if value in (None, ""):
        return None
    return _fernet().encrypt(str(value).encode("utf-8")).decode("utf-8")

def decrypt_value(value):
    if not value:
        return ""
    try:
        return _fernet().decrypt(value.encode("utf-8")).decode("utf-8")
    except InvalidToken:
        return "[ошибка расшифрования]"
