"""
Security utilities:
    - bcrypt-хеширование паролей
    - JWT (HS256) для аутентификации
    - SHA256-подпись для проверки webhook'а
"""

import hashlib
import hmac
from datetime import datetime, timedelta, timezone

import bcrypt
import jwt

from app.core.config import get_settings

settings = get_settings()


# ────────── passwords ──────────

def hash_password(password: str) -> str:
    salt = bcrypt.gensalt()
    hashed = bcrypt.hashpw(password.encode("utf-8"), salt)
    return hashed.decode("utf-8")


def verify_password(password: str, password_hash: str) -> bool:
    try:
        return bcrypt.checkpw(password.encode("utf-8"), password_hash.encode("utf-8"))
    except (ValueError, TypeError):
        return False


# ────────── JWT ──────────

def create_access_token(user_id: int, is_admin: bool = False) -> str:
    now = datetime.now(timezone.utc)
    payload = {
        "sub": str(user_id),
        "is_admin": is_admin,
        "iat": int(now.timestamp()),
        "exp": int((now + timedelta(minutes=settings.jwt_expires_minutes)).timestamp()),
    }
    return jwt.encode(payload, settings.jwt_secret, algorithm=settings.jwt_algorithm)


def decode_access_token(token: str) -> dict:
    return jwt.decode(token, settings.jwt_secret, algorithms=[settings.jwt_algorithm])


# ────────── webhook signature ──────────

def build_webhook_signature(
    account_id: int,
    amount: str,
    transaction_id: str,
    user_id: int,
    secret_key: str | None = None,
) -> str:
    """
    Формирование SHA256-подписи по ТЗ:
    SHA256({account_id}{amount}{transaction_id}{user_id}{secret_key})

    Ключи берутся в алфавитном порядке: account_id, amount, transaction_id, user_id.
    """
    secret = secret_key if secret_key is not None else settings.webhook_secret_key
    raw = f"{account_id}{amount}{transaction_id}{user_id}{secret}"
    return hashlib.sha256(raw.encode("utf-8")).hexdigest()


def verify_webhook_signature(
    account_id: int,
    amount: str,
    transaction_id: str,
    user_id: int,
    signature: str,
    secret_key: str | None = None,
) -> bool:
    expected = build_webhook_signature(
        account_id=account_id,
        amount=amount,
        transaction_id=transaction_id,
        user_id=user_id,
        secret_key=secret_key,
    )
    # constant-time compare для защиты от timing-атак
    return hmac.compare_digest(expected, signature)
