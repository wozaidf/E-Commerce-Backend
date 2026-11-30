from typing import Literal

from pydantic import BaseModel, ConfigDict, Field, SecretStr


# 注册请求模型，规定前端需要传给后端什么数据
class RegisterRequest(BaseModel):
    # extra="forbid" 负责限制未定义的字段，注册接口不接受角色等额外字段，防止自行指定管理员。
    model_config = ConfigDict(extra="forbid")

    username: str = Field(min_length=1, max_length=100, pattern=r"^\S+$")
    password: SecretStr = Field(min_length=8)


# 注册响应模型，规定后端需要返回给前端什么数据
class RegisteredUser(BaseModel):
    id: int
    username: str
    role: Literal["customer", "admin"] = "customer"


# 登录请求模型
class LoginRequest(BaseModel):
    username: str
    password: SecretStr


# 登录响应模型
class LoginResponse(BaseModel):
    access_token: str
    token_type: str = "bearer"
    refresh_token: str


# 刷新令牌请求参数模型
class RefreshRequest(BaseModel):
    refresh_token: str


# 刷新令牌响应模型
class RefreshResponse(BaseModel):
    access_token: str
    refresh_token: str
    token_type: str = "bearer"


# 退出登录请求模型
class LogoutRequest(BaseModel):
    refresh_token: str = Field(min_length=1)


# 退出登录响应模型
class LogoutResponse(BaseModel):
    revoked: bool = True
