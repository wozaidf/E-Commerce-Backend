from logging import exception

from pymysql import Connection
from redis import Redis, RedisError
from pymysql.cursors import DictCursor
from pydantic import ValidationError
from src.core.business_exceptions import (
    CategoryNotFoundException, CategoryAlreadyExistsException,
    InvalidCategoryHierarchyException, ProductNotFoundException,
    LockAcquisitionTimeoutException, InsufficientStockException
)

from src.schemas.inventory import AdjustInventoryRequest, AdjustInventoryResponse

import logging

logger = logging.getLogger(__name__)


# 调整库存的服务函数
def adjust_inventory_server(
        product_id: int,
        request: AdjustInventoryRequest,
        connection: Connection,
        redis_client: Redis,
        user_id: int
) -> AdjustInventoryResponse:
    try:
        # 1、从 products 表中查询商品是否存在，并添加排他锁
        with connection.cursor(DictCursor) as cursor:
            cursor.execute("SELECT id, stock FROM products WHERE id = %s FOR UPDATE", product_id)
            product = cursor.fetchone()
            if product is None:
                raise ProductNotFoundException(f"商品ID {product_id} 不存在")

            # 2、计算调整后的库存，判断库存是否小于 0
            new_inventory = product['stock'] + request.delta
            if new_inventory < 0:
                raise InsufficientStockException()

            # 3、更新 products 表中的库存数量（UPDATE自动加锁）
            cursor.execute("UPDATE products SET stock = %s WHERE id = %s", (new_inventory, product_id))

            # 4、向 inventory_logs 表中插入一条库存调整记录
            cursor.execute(
                "INSERT INTO inventory_logs (product_id, delta, before_stock,after_stock,reason,operator_id) VALUES (%s, %s, %s, %s, %s, %s)",
                (product_id, request.delta, product['stock'], new_inventory, request.reason, user_id))

            # 5、提交 MySQL 事务
            connection.commit()
    except Exception:
        connection.rollback()
        raise
    # 6、删除 Redis 中相关的商品缓存
    try:
        # 删除商品详情缓存
        product_cache_key = f"products:detail:{product_id}"
        redis_client.delete(product_cache_key)

        # 删除商品列表缓存
        for key in redis_client.scan_iter(
                match="products:list:*",
                count=100
        ):
            redis_client.delete(key)
    except RedisError:
        logger.exception("Redis 缓存删除失败")
    # 7、返回调整后的库存信息
    return AdjustInventoryResponse(
        product_id=product_id,
        stock=new_inventory
    )
