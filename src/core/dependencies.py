# 身份认证、权限依赖
from typing import Annotated

from fastapi import Depends
from fastapi.security import HTTPBearer, HTTPAuthorizationCredentials
from pymysql import Connection

from src.core.business_exceptions import (
    UnauthorizedException,
    InvalidTokenException,
    ForbiddenException,
)
from src.core.security import verify_token
from src.db.mysql import get_connection
from src.schemas.user import GetUserResponse
from src.services.user import get_user_info

bearer_scheme = HTTPBearer(auto_error=False)


# 获取当前登录用户 ID
def get_current_user_id(
        credentials: Annotated[
            HTTPAuthorizationCredentials | None,
            Depends(bearer_scheme)
        ],
) -> int:
    # 1. 判断请求头中是否携带 Bearer Token
    if credentials is None:
        raise UnauthorizedException()

    # 2. 验证访问令牌
    data = verify_token(credentials.credentials, "access")

    # 3. 获取当前用户 ID
    try:
        return int(data["sub"])
    except (ValueError, TypeError) as exc:
        raise InvalidTokenException() from exc


# 管理员验证：检查当前用户是不是管理员，需要管理员权限的接口通过 Depends 调用（先验证access token然后根据根据获取的用户id去数据库中获取用户role，判断是不是admin）
def require_admin(
        user_id: Annotated[int, Depends(get_current_user_id)],
        connection: Annotated[Connection, Depends(get_connection)],
) -> GetUserResponse:
    # 1、查询当前用户的信息，使用数据库中最新的角色
    user = get_user_info(user_id, connection)

    # 2、普通用户不能访问管理员接口
    if user.role != "admin":
        raise ForbiddenException()

    # 3、返回管理员信息，接口需要时可以直接使用
    return user
