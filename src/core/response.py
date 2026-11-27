from typing import Generic, TypeVar
from pydantic import BaseModel

# 统一响应模块（返回的数据是什么格式）

T = TypeVar("T")

class ApiResponse(BaseModel, Generic[T]):
    code: int = 0
    message: str = "操作成功"
    data: T | None = None


def success(data=None, message="操作成功"):
    return ApiResponse(
        code=0,
        message=message,
        data=data
    )


def error(code: int, message: str, data=None):
    return ApiResponse(
        code=code,
        message=message,
        data=data
    )