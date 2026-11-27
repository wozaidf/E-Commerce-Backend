from fastapi import APIRouter

from src.core.response import ApiResponse, success

router = APIRouter(tags=["user"])

# 获取当前用户信息
@router.get("/me")
async def get_current_user_info():
    pass


# 获取用户列表
@router.get("")
async def get_users():
    pass


# 修改用户状态
@router.patch("/{id}/status")
async def update_user_status(id: int):
    pass