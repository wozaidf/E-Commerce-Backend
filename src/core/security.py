# 密码加密、JWT 签发与解析
import jwt
from typing import Literal
from src.core.business_exceptions import (
    AccessTokenExpiredException, RefreshTokenExpiredException, InvalidTokenException,
)
from uuid import uuid4
from datetime import datetime, timedelta, timezone
from pwdlib import PasswordHash
from src.core.config import settings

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
        # 给每个 Token 加一个随机编号，防止同一个用户在同一秒生成两个一样的 Token
        "jti": uuid4().hex,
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
    return refresh_token


# 验证 JWT，返回令牌中保存的数据
def verify_token(token: str, token_type: Literal["access", "refresh"]) -> dict:
    # 1. 验证签名和有效期，并检查有没有必要的字段
    try:
        data = jwt.decode(
            token,
            settings.JWT_SECRET_KEY,
            algorithms=[settings.JWT_ALGORITHM],
            options={"require": ["exp", "sub", "type"]},
        )
    except jwt.ExpiredSignatureError as exc:
        # 访问令牌和刷新令牌过期时，返回的提示不同
        if token_type == "access":
            raise AccessTokenExpiredException() from exc
        raise RefreshTokenExpiredException() from exc
    except jwt.InvalidTokenError as exc:
        raise InvalidTokenException() from exc

    # 2. 判断令牌类型，防止把 refresh_token 当成 access_token 使用
    if data["type"] != token_type:
        raise InvalidTokenException()

    # 3. 返回解析出来的数据，调用的地方可以从里面取用户 ID
    return data



