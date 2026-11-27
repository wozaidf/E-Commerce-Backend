from pymysql import Connection
from typing import Annotated

from fastapi import APIRouter, Depends, status

from src.core.database import get_connection
from src.schemas.auth import RegisteredUser, RegisterRequest
from src.services.auth import register_user

from src.core.response import ApiResponse, success

router = APIRouter(tags=["auth"])


# 用户注册
@router.post("/register", status_code=status.HTTP_201_CREATED, response_model=ApiResponse[RegisteredUser])
def register(payload: RegisterRequest, connection: Annotated[Connection, Depends(get_connection)], ):
    return success(data=register_user(payload, connection))


# 用户登录
@router.post("/login")
async def login():
    pass


# 刷新令牌
@router.post("/refresh")
async def refresh():
    pass


# 退出登录
@router.post("/logout")
async def logout():
    pass
