import jwt
import hashlib
from datetime import datetime, timedelta, timezone
from pwdlib import PasswordHash
from src.core.config import settings
from src.db.redis import redis_client

# 默认使用 Argon2id，并自动生成随机盐。
password_hasher = PasswordHash.recommended()


# JWT 令牌生成公共函数
def _create_token(
        data: dict,
        expires_delta: timedelta,
        token_type: str,
) -> str:
    to_encode = data.copy()
    now = datetime.now(timezone.utc)

    to_encode.update({
        "exp": now + expires_delta,
        "iat": now,
        "type": token_type,
    })

    return jwt.encode(to_encode, settings.JWT_SECRET_KEY, algorithm=settings.JWT_ALGORITHM)


# 生成访问令牌
def create_access_token(data: dict) -> str:
    return _create_token(
        data=data,
        expires_delta=timedelta(minutes=settings.ACCESS_TOKEN_EXPIRE_MINUTES),
        token_type="access",
    )


# 生成刷新令牌
def create_refresh_token(data: dict) -> str:
    # expires_delta 就是一个表示 Refresh Token 有效时长的 timedelta 对象
    expires_delta = timedelta(
        days=settings.REFRESH_TOKEN_EXPIRE_DAYS
    )

    # 生成 Refresh Token
    refresh_token = _create_token(
        data=data,
        expires_delta=expires_delta,
        token_type="refresh"
    )

    # 计算 Refresh Token 的哈希值
    token_hash = hashlib.sha256(
        refresh_token.encode()
    ).hexdigest()

    # 存入 Redis
    redis_client.setex(
        name=f"refresh_token_hash_key:{token_hash}",
        value=str(data["sub"]),
        time=int(expires_delta.total_seconds()),
    )

    return refresh_token