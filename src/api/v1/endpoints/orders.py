from fastapi import APIRouter, status, Depends
from src.core.response import ApiResponse, success
from pymysql import Connection
from redis import Redis
from typing import Annotated
from src.db.mysql import get_connection
from src.db.redis import get_redis
from src.core.dependencies import get_current_user_id, require_admin

from src.schemas.orders import OrderResponse, OrderRequest, CancelOrderResponse

from src.services.orders import create_order_server, cancel_order_server

router = APIRouter(tags=["订单管理"])


# 用户提交订单接口
@router.post("",
             status_code=status.HTTP_201_CREATED,
             response_model=ApiResponse[OrderResponse],
             )
def create_order(
        request: OrderRequest,
        connection: Annotated[Connection, Depends(get_connection)],
        redis_client: Annotated[Redis, Depends(get_redis)],
        user_id: Annotated[str, Depends(get_current_user_id)]
):
    return success(create_order_server(request, connection, redis_client, user_id))


# 用户取消订单接口
@router.get("/{id}/cancel",
            status_code=status.HTTP_200_OK,
            response_model=ApiResponse[CancelOrderResponse]
            )
def cancel_order(
        id: int,
        connection: Annotated[Connection, Depends(get_connection)],
        redis_client: Annotated[Redis, Depends(get_redis)],
        user_id: Annotated[str, Depends(get_current_user_id)]
):
    return success(cancel_order_server(id, connection, redis_client, user_id))
