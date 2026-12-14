import hashlib
import secrets
from argon2 import PasswordHasher
from cryptography.fernet import Fernet, InvalidToken
from .config import SECRET_KEY

_password_hasher = PasswordHasher()

def hash_password(password: str) -> str:
    return _password_hasher.hash(password)

def verify_password(password: str, encoded: str) -> bool:
    try:
        return _password_hasher.verify(encoded, password)
    except Exception:
        return False

def new_session_token() -> str:
    return secrets.token_urlsafe(48)

def token_hash(token: str) -> str:
    return hashlib.sha256(token.encode("utf-8")).hexdigest()

def encrypt_value(value: str) -> str:
    if not SECRET_KEY:
        raise RuntimeError("MEDIAHUB_SECRET_KEY is not configured")
    return Fernet(SECRET_KEY.encode("ascii")).encrypt(value.encode("utf-8")).decode("ascii")

def decrypt_value(value: str) -> str:
    if not SECRET_KEY:
        raise RuntimeError("MEDIAHUB_SECRET_KEY is not configured")
    try:
        return Fernet(SECRET_KEY.encode("ascii")).decrypt(value.encode("ascii")).decode("utf-8")
    except InvalidToken as exc:
        raise RuntimeError("Could not decrypt stored service settings; check MEDIAHUB_SECRET_KEY") from exc
