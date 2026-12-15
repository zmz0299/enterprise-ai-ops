"""密码哈希与 JWT 访问令牌签发、校验安全模块。"""

from datetime import datetime, timedelta, timezone
from typing import Any

import jwt
from jwt import InvalidTokenError
from pwdlib import PasswordHash

from app.core.config import get_settings

# 使用 FastAPI 官方推荐的现代密码哈希器（默认采用 Argon2 算法）
password_hasher = PasswordHash.recommended()


def hash_password(plain_password: str) -> str:
    """将用户明文密码进行不可逆哈希，返回可安全存入数据库的密文。"""
    return password_hasher.hash(plain_password)


def verify_password(plain_password: str, password_hash: str) -> bool:
    """校验用户输入的明文密码是否与数据库存储的哈希密文一致。"""
    return password_hasher.verify(plain_password, password_hash)


def create_access_token(
    subject: str,
    role: str,
    expires_delta: timedelta | None = None,
) -> str:
    """签发带有有效期和防伪签名的 JWT 访问令牌（电子门禁卡）。"""
    settings = get_settings()
    now = datetime.now(timezone.utc)
    expire_at = now + (
        expires_delta
        if expires_delta is not None
        else timedelta(minutes=settings.jwt_access_token_expire_minutes)
    )

    # JWT 载荷内容（注意：严禁放入密码等敏感信息）
    payload: dict[str, Any] = {
        "sub": subject,  # 门禁卡所属用户 ID
        "role": role,  # 用户角色标识
        "iat": now,  # 签发时间戳
        "exp": expire_at,  # 过期时间戳，校验时会自动检查是否过期
    }
    return jwt.encode(
        payload,
        settings.jwt_secret_key,
        algorithm=settings.jwt_algorithm,
    )


def decode_access_token(token: str) -> dict[str, Any]:
    """解析并校验 JWT 签名和有效期；若令牌无效或已过期，抛出 InvalidTokenError。"""
    settings = get_settings()
    try:
        return jwt.decode(
            token,
            settings.jwt_secret_key,
            algorithms=[settings.jwt_algorithm],
        )
    except InvalidTokenError:
        raise
