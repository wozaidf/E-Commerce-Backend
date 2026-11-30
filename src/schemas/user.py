from pydantic import BaseModel, Field
from typing import Literal, Generic, TypeVar


# 获取用户信息的返回模板
class GetUserResponse(BaseModel):
    id: int
    username: str
    role: Literal["customer", "admin"] = "customer"
    status: int | None = None


# 管理员获取用户列表请求模板
class GetUserlistRequest(BaseModel):
    page: int = Field(default=1, ge=1)
    page_size: int = Field(default=10, ge=1, le=100)


T = TypeVar("T")


# 管理员获取用户列表响应模板
class PageResponse(BaseModel, Generic[T]):
    total: int
    page: int
    page_size: int
    total_pages: int
    items: list[T]


# 修改用户状态请求模板
class UpdateUserStatusRequest(BaseModel):
    # 1 表示启用，0 表示禁用，只接受整数，防止把 true 当成 1
    status: int = Field(strict=True, ge=0, le=1)
