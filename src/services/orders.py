from pymysql import Connection
from redis import Redis, RedisError
from pymysql.cursors import DictCursor
from pydantic import ValidationError
from src.core.business_exceptions import (
    ProductNotFoundException, InsufficientStockException,
    ProductNotOnSaleException, OrderItemsNotFoundException,
    OrderNotFoundException, OrderStatusConflictException, InventoryReleaseException
)
import uuid
from datetime import datetime, timedelta
from uuid import uuid4

from decimal import Decimal
from src.schemas.orders import OrderResponse, OrderRequest, CancelOrderResponse

import logging

logger = logging.getLogger(__name__)


# 计算订单总额函数
def calculate_total_amount(order_items: list[dict]) -> Decimal:
    total_amount = Decimal("0.00")

    for item in order_items:
        total_amount += item["unit_price"] * item["quantity"]

    return total_amount


# 用户订单服务函数
def create_order_server(
        request: OrderRequest,
        connection: Connection,
        redis_client: Redis,
        user_id: int
) -> OrderResponse:
    # 1、合并重复商品的购买数量
    product_quantities = {}

    for item in request.items:
        product_quantities[item.product_id] = (
                product_quantities.get(item.product_id, 0)
                + item.quantity
        )

    # 根据商品 ID 排序，降低数据库死锁发生的概率
    product_ids = sorted(product_quantities.keys())

    # 保存订单明细信息
    order_items = []

    try:
        # 2、开启 MySQL 事务
        connection.begin()

        with connection.cursor(DictCursor) as cursor:

            # 3、依次查询商品信息并添加排他锁
            for product_id in product_ids:

                cursor.execute(
                    """
                    SELECT id, name, price, stock, status
                    FROM products
                    WHERE id = %s
                    FOR UPDATE
                    """,
                    (product_id,)
                )

                product = cursor.fetchone()

                # 4、判断商品是否存在、是否上架以及库存是否充足
                if product is None:
                    raise ProductNotFoundException()

                if product["status"] != 1:
                    raise ProductNotOnSaleException()

                quantity = product_quantities[product_id]

                if product["stock"] < quantity:
                    raise InsufficientStockException()

                # 保存商品信息及价格快照
                order_items.append({
                    "product_id": product_id,
                    "product_name": product["name"],
                    "unit_price": product["price"],
                    "quantity": quantity,
                    "subtotal": product["price"] * quantity
                })

            # 5、计算订单总金额
            total_amount = calculate_total_amount(order_items)

            # 6、生成唯一订单编号和订单支付截止时间
            order_no = uuid4().hex
            order_status = "pending"
            expires_at = datetime.now() + timedelta(minutes=30)

            # 7、通过 SQL 条件原子更新机制预占商品库存
            for item in order_items:
                cursor.execute(
                    """
                    UPDATE products
                    SET stock = stock - %s,
                        locked_stock = locked_stock + %s
                    WHERE id = %s
                    AND stock >= %s
                    AND status = 1
                    """,
                    (
                        item["quantity"],
                        item["quantity"],
                        item["product_id"],
                        item["quantity"]
                    )
                )

                if cursor.rowcount != 1:
                    raise InsufficientStockException()

            # 8、向 orders 表中插入订单记录
            cursor.execute(
                """
                INSERT INTO orders (
                    order_no,
                    user_id,
                    status,
                    amount,
                    expires_at
                )
                VALUES (%s, %s, %s, %s, %s)
                """,
                (
                    order_no,
                    user_id,
                    order_status,
                    total_amount,
                    expires_at
                )
            )

            # 获取订单主键 ID
            order_id = cursor.lastrowid

            # 9、向 order_items 表中批量插入订单明细
            cursor.executemany(
                """
                INSERT INTO order_items (
                    order_id,
                    product_id,
                    product_name,
                    unit_price,
                    quantity,
                    subtotal
                )
                VALUES (%s, %s, %s, %s, %s, %s)
                """,
                [
                    (
                        order_id,
                        item["product_id"],
                        item["product_name"],
                        item["unit_price"],
                        item["quantity"],
                        item["subtotal"]
                    )
                    for item in order_items
                ]
            )

        # 10、提交 MySQL 事务，释放排他锁
        connection.commit()

    except Exception:
        connection.rollback()
        raise

    # 11、删除 Redis 中相关的商品缓存
    try:
        # 删除商品详情缓存
        for product_id in product_ids:
            redis_client.delete(
                f"products:detail:{product_id}"
            )

        # 删除商品列表缓存
        for key in redis_client.scan_iter(
                match="products:list:*",
                count=100
        ):
            redis_client.delete(key)

    except RedisError:
        logger.exception("Redis 商品缓存删除失败")

    # 12、返回创建成功的订单信息
    return OrderResponse(
        id=order_id,
        order_no=order_no,
        status=order_status,
        amount=total_amount,
        expires_at=expires_at
    )


# 用户取消订单服务函数
def cancel_order_server(
        order_id: int,
        connection: Connection,
        redis_client: Redis,
        user_id: int
) -> CancelOrderResponse:
    try:
        # 1、开启 MySQL 事务
        connection.begin()

        with connection.cursor(DictCursor) as cursor:

            # 2、查询当前用户的订单信息，并添加排他锁
            cursor.execute(
                """
                SELECT id, status
                FROM orders
                WHERE id = %s AND user_id = %s
                FOR UPDATE
                """,
                (order_id, user_id)
            )

            order = cursor.fetchone()

            # 3、判断订单是否存在
            if order is None:
                raise OrderNotFoundException()

            # 4、判断订单状态（幂等性控制）
            if order["status"] == "cancelled":
                connection.commit()

                return CancelOrderResponse(
                    id=order_id,
                    status="cancelled"
                )

            # 只有待支付订单才允许取消
            if order["status"] != "pending":
                raise OrderStatusConflictException()

            # 5、查询订单明细，并按照商品 ID 升序排序
            # 统一加锁顺序，降低数据库死锁发生的概率
            cursor.execute(
                """
                SELECT product_id, quantity
                FROM order_items
                WHERE order_id = %s
                ORDER BY product_id ASC
                """,
                (order_id,)
            )

            order_items = cursor.fetchall()

            # 防止异常订单缺少订单明细
            if not order_items:
                raise OrderItemsNotFoundException()

            # 6、依次释放商品预占库存（条件原子更新）
            for item in order_items:
                cursor.execute(
                    """
                    UPDATE products
                    SET stock = stock + %s,
                        locked_stock = locked_stock - %s
                    WHERE id = %s
                    AND locked_stock >= %s
                    """,
                    (
                        item["quantity"],
                        item["quantity"],
                        item["product_id"],
                        item["quantity"]
                    )
                )

                # 判断库存是否释放成功
                if cursor.rowcount != 1:
                    raise InventoryReleaseException()

            # 7、更新订单状态及取消时间
            cursor.execute(
                """
                UPDATE orders
                SET status = 'cancelled',
                    cancelled_at = CURRENT_TIMESTAMP
                WHERE id = %s
                AND status = 'pending'
                """,
                (order_id,)
            )

            # 判断订单状态是否更新成功
            if cursor.rowcount != 1:
                raise OrderStatusConflictException()

        # 8、提交 MySQL 事务，释放排他锁
        connection.commit()

    except Exception:
        connection.rollback()
        raise

    # 9、删除 Redis 中相关的商品缓存
    try:
        # 删除商品详情缓存
        for item in order_items:
            product_id = item["product_id"]

            redis_client.delete(
                f"products:detail:{product_id}"
            )

        # 删除商品列表缓存
        for key in redis_client.scan_iter(
                match="products:list:*",
                count=100
        ):
            redis_client.delete(key)

    except RedisError:
        logger.exception("Redis 商品缓存删除失败")

    # 10、返回订单取消结果
    return CancelOrderResponse(
        id=order_id,
        status="cancelled"
    )
