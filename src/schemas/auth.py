from typing import Literal

from pydantic import BaseModel, ConfigDict, Field, SecretStr

# 请求模型，规定前端需要传给后端什么数据
class RegisterRequest(BaseModel):
    # extra="forbid" 负责限制未定义的字段，注册接口不接受角色等额外字段，防止自行指定管理员。
    model_config = ConfigDict(extra="forbid")

    username: str = Field(min_length=1, max_length=100, pattern=r"^\S+$")
    password: SecretStr = Field(min_length=8)

# 响应模型，规定后端需要返回给前端什么数据
class RegisteredUser(BaseModel):
    id: int
    username: str
    role: Literal["customer"] = "customer"
