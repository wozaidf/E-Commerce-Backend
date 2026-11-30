from fastapi import APIRouter, status, Depends, Query, Path
from src.core.response import ApiResponse, success
from src.schemas.user import GetUserResponse, PageResponse, GetUserlistRequest, UpdateUserStatusRequest
from typing import Annotated
from pymysql import Connection
from src.db.mysql import get_connection
from src.core.dependencies import get_current_user_id, require_admin
from src.services.user import get_user_info, get_user_list, change_user_status

router = APIRouter(tags=["user"])


# 获取当前用户信息
@router.get("/me", status_code=status.HTTP_200_OK, response_model=ApiResponse[GetUserResponse])
def get_current_user_info(user_id: Annotated[int, Depends(get_current_user_id)],
                          connection: Annotated[Connection, Depends(get_connection)]):
    return success(data=get_user_info(user_id, connection))


# 获取用户列表
@router.get("", status_code=status.HTTP_200_OK, response_model=ApiResponse[PageResponse[GetUserResponse]],
            dependencies=[Depends(require_admin)])
# dependencies=[Depends(require_admin)]只需要确认require_admin函数能够正常运行就可以确认该用户是admin
def get_users(payload: Annotated[GetUserlistRequest, Query()],
              connection: Annotated[Connection, Depends(get_connection)]):
    return success(data=get_user_list(payload, connection))


# 修改用户状态
@router.patch(
    "/{id}/status",
    status_code=status.HTTP_200_OK,
    response_model=ApiResponse[GetUserResponse],
    dependencies=[Depends(require_admin)],
)
def update_user_status(
        id: Annotated[int, Path(ge=1)],
        payload: UpdateUserStatusRequest,
        connection: Annotated[Connection, Depends(get_connection)],
):
    return success(data=change_user_status(id, payload, connection))
