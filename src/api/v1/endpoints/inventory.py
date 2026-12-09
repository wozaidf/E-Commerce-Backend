from fastapi import APIRouter, status, Depends, Query
from src.core.response import ApiResponse, success
from pymysql import Connection
from redis import Redis
from typing import Annotated
from src.db.mysql import get_connection
from src.db.redis import get_redis
from src.core.dependencies import require_admin
from src.schemas.inventory import AdjustInventoryRequest, AdjustInventoryResponse
from src.services.inventory import adjust_inventory_server

router = APIRouter(tags=["库存与购物车"])


# 管理员库存调整接口
@router.post("/inventory/{product_id}/adjust",
             status_code=status.HTTP_200_OK,
             response_model=ApiResponse[AdjustInventoryResponse],
             )
def adjust_inventory(
        product_id: int,
        request: AdjustInventoryRequest,
        connection: Annotated[Connection, Depends(get_connection)],
        redis_client: Annotated[Redis, Depends(get_redis)],
        user_id: Annotated[int, Depends(require_admin)]  # 获取当前管理员用户ID
):
    # 实现库存调整逻辑
    return success(adjust_inventory_server(product_id, request, connection, redis_client, user_id))
