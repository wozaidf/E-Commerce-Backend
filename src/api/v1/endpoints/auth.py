from pymysql import Connection
from typing import Annotated

from fastapi import APIRouter, Depends, status

from src.db.mysql import get_connection
from src.schemas.auth import RegisteredUser, RegisterRequest, LoginRequest, LoginResponse, RefreshRequest, \
    RefreshResponse, LogoutRequest, LogoutResponse
from src.services.auth import register_user, login_user, refresh_token, logout_user
from src.core.dependencies import get_current_user_id

from src.core.response import ApiResponse, success

router = APIRouter(tags=["auth"])


# 用户注册
@router.post("/register", status_code=status.HTTP_201_CREATED, response_model=ApiResponse[RegisteredUser])
def register(payload: RegisterRequest, connection: Annotated[Connection, Depends(get_connection)]):
    return success(data=register_user(payload, connection))


# 用户登录
@router.post("/login", status_code=status.HTTP_200_OK, response_model=ApiResponse[LoginResponse])
async def login(payload: LoginRequest, connection: Annotated[Connection, Depends(get_connection)]):
    return success(data=login_user(payload, connection))


# 刷新令牌（刷新access token，轮换refesh token）
@router.post("/refresh", status_code=status.HTTP_200_OK, response_model=ApiResponse[RefreshResponse])
async def refresh(payload: RefreshRequest):
    return success(data=refresh_token(payload))


# 退出登录
@router.post("/logout", status_code=status.HTTP_200_OK, response_model=ApiResponse[LogoutResponse])
def logout(payload: LogoutRequest, user_id: Annotated[str, Depends(get_current_user_id)]):
    return success(data=logout_user(payload, user_id))
