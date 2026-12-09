from pymysql import Connection
from redis import Redis, RedisError
from pymysql.cursors import DictCursor
from src.schemas.product import GetProductListRequest, ProductListItem
from src.schemas.user import PageResponse
from pydantic import ValidationError
import json
import hashlib
import uuid
import time

from src.core.business_exceptions import (
    CategoryNotFoundException, CategoryAlreadyExistsException,
    InvalidCategoryHierarchyException, ProductNotFoundException,
    LockAcquisitionTimeoutException
)

from src.schemas.product import (
    CategoryItem, ProductCategoryResponse, CreateProductCategoryRequest,
    CreateProductCategoryResponse, UpdateProductCategoryRequest,
    UpdateProductCategoryResponse, ProductDetailResponse, CreateProductRequest,
    UpdateProductRequest
)

import logging

logger = logging.getLogger(__name__)

# 商品列表缓存有效期
PRODUCT_LIST_CACHE_TTL = 60

# 商品详情缓存有效期
PRODUCT_DETAIL_CACHE_TTL = 300

# 商品空值缓存有效期
PRODUCT_NULL_CACHE_TTL = 30  # 30秒的空值缓存，防止缓存穿透

PRODUCT_DETAIL_LOCK_TTL = 5  # 商品详情互斥锁有效期，单位秒

PRODUCT_NULL_CACHE_VALUE = "NULL"  # 商品空值缓存的特殊标记

PRODUCT_DETAIL_LOCK_WAIT_TIMEOUT = 3  # 获取商品详情互斥锁的最大等待时间，单位秒

PRODUCT_DETAIL_LOCK_RETRY_INTERVAL = 0.1  # 获取商品详情互斥锁失败后的重试间隔，单位秒


# 获取商品分类列表服务
def list_product_categories(connection: Connection) -> ProductCategoryResponse:
    # 1、查询商品分类列表
    with connection.cursor(DictCursor) as cursor:
        cursor.execute(
            "SELECT id, name, parent_id FROM product_categories ORDER BY id"
        )
        categories = cursor.fetchall()

    # 2、转换成响应模型，没有分类时返回空列表
    items = [CategoryItem(**category) for category in categories]
    return ProductCategoryResponse(items=items)


# 创建商品分类服务
def create_category(request: CreateProductCategoryRequest, connection: Connection) -> CreateProductCategoryResponse:
    try:
        with connection.cursor(DictCursor) as cursor:
            # 1、子分类必须有有效的父分类，锁定父记录直到事务结束
            if request.parent_id is not None:
                cursor.execute(
                    "SELECT id FROM product_categories WHERE id = %s FOR UPDATE",
                    (request.parent_id,),
                )
                if cursor.fetchone() is None:
                    raise CategoryNotFoundException()

            # 2、检查同一父分类下的重名；<=> 可以比较 NULL（顶级分类）
            cursor.execute(
                "SELECT id FROM product_categories WHERE name = %s AND parent_id <=> %s LIMIT 1",
                (request.name, request.parent_id),
            )
            if cursor.fetchone() is not None:
                raise CategoryAlreadyExistsException()

            # 3、写入分类并获取数据库生成的 ID
            cursor.execute(
                "INSERT INTO product_categories (name, parent_id) VALUES (%s, %s)",
                (request.name, request.parent_id),
            )
            result = CreateProductCategoryResponse(
                id=cursor.lastrowid, name=request.name, parent_id=request.parent_id,
            )
        connection.commit()
    except Exception:
        connection.rollback()
        raise

    return result


# 修改商品分类
def update_category(
        id: int,
        request: UpdateProductCategoryRequest,
        connection: Connection
) -> UpdateProductCategoryResponse:
    try:
        with connection.cursor(DictCursor) as cursor:
            # 1、锁定目标分类，保证校验和更新在同一事务内完成
            cursor.execute(
                "SELECT id, name, parent_id FROM product_categories WHERE id = %s FOR UPDATE",
                (id,),
            )
            category = cursor.fetchone()
            if category is None:
                raise CategoryNotFoundException()

            # 2、没提交的字段保留原值；显式提交 parent_id=null 表示改为顶级分类
            changes = request.model_dump(exclude_unset=True)
            name = changes.get("name", category["name"])
            parent_id = changes.get("parent_id", category["parent_id"])

            # 3、沿新父分类向上检查并锁定祖先，防止形成循环
            if "parent_id" in changes:
                ancestor_id = parent_id
                visited = {id}
                while ancestor_id is not None:
                    if ancestor_id in visited:
                        raise InvalidCategoryHierarchyException()
                    visited.add(ancestor_id)
                    cursor.execute(
                        "SELECT id, parent_id FROM product_categories WHERE id = %s FOR UPDATE",
                        (ancestor_id,),
                    )
                    ancestor = cursor.fetchone()
                    if ancestor is None:
                        raise CategoryNotFoundException()
                    ancestor_id = ancestor["parent_id"]

            # 4、检查最终名称与父分类组合，排除当前分类自身
            cursor.execute(
                "SELECT id FROM product_categories "
                "WHERE name = %s AND parent_id <=> %s AND id <> %s LIMIT 1",
                (name, parent_id, id),
            )
            if cursor.fetchone() is not None:
                raise CategoryAlreadyExistsException()

            # 5、更新并构建响应；不根据受影响行数判断是否存在（原值提交也应成功）
            cursor.execute(
                "UPDATE product_categories SET name = %s, parent_id = %s WHERE id = %s",
                (name, parent_id, id),
            )
            result = UpdateProductCategoryResponse(id=id, name=name, parent_id=parent_id)
        # 释放锁定并提交事务，出错时回滚
        connection.commit()
    except Exception:
        connection.rollback()
        raise

    return result


# 获取分页商品列表 MySQL 查询服务
def query_product_list(
        request: GetProductListRequest,
        connection: Connection,
) -> PageResponse[ProductListItem]:
    try:
        with connection.cursor(DictCursor) as cursor:
            # 1、多条件动态 SQL 查询
            conditions = ["status = %s"]
            params = [1]  # 1 表示上架，与数据库 status 的整数类型一致

            # 分类筛选
            if request.category_id is not None:
                conditions.append("category_id = %s")
                params.append(request.category_id)

            # 关键词筛选
            if request.keyword:
                conditions.append("name LIKE %s")
                params.append(f"%{request.keyword}%")

            # 拼接查询条件
            where_clause = " AND ".join(conditions)

            # 2、查询符合条件的商品总数
            count_sql = f"""
            SELECT COUNT(*) AS total
            FROM products
            WHERE {where_clause}
            """

            cursor.execute(count_sql, params)
            total = cursor.fetchone()["total"]

            # 3、计算分页偏移量
            offset = (request.page - 1) * request.page_size

            # 4、查询当前页商品
            sql = f"""
                SELECT p.id, p.name, p.category_id, p.price, p.stock
                FROM products AS p
                JOIN (
                    SELECT id
                    FROM products
                    WHERE {where_clause}
                    ORDER BY id DESC
                    LIMIT %s OFFSET %s
                ) AS temp
                ON p.id = temp.id
                ORDER BY p.id DESC
            """

            params.extend([request.page_size, offset])

            cursor.execute(sql, params)
            products = cursor.fetchall()

            # 5、封装分页查询结果
            return PageResponse[ProductListItem](
                page=request.page,
                page_size=request.page_size,
                total=total,
                total_pages=(total + request.page_size - 1) // request.page_size,
                items=[
                    ProductListItem(**product)
                    for product in products
                ]
            )

    except Exception:
        raise


# 生成用于商品列表查询 Redis 的 Key
def build_product_list_cache_key(
        request: GetProductListRequest
) -> str:
    params = {
        "page": request.page,
        "page_size": request.page_size,
        "category_id": request.category_id,
        "keyword": request.keyword or None
    }

    raw_key = json.dumps(
        params,
        sort_keys=True,
        ensure_ascii=False
    )

    key_hash = hashlib.sha256(
        raw_key.encode("utf-8")
    ).hexdigest()

    return f"products:list:{key_hash}"


# 获取分页商品列表服务
def get_product_list(
        request: GetProductListRequest,
        connection: Connection,
        redis_client: Redis
) -> PageResponse[ProductListItem]:
    # 1、根据请求参数生成 Redis 缓存 Key
    cache_key = build_product_list_cache_key(request)

    # 2、尝试从 Redis 中获取分页商品列表
    try:
        cached_data = redis_client.get(cache_key)

        # 缓存命中，直接返回查询结果
        if cached_data is not None:
            return PageResponse[ProductListItem].model_validate_json(
                cached_data
            )

    except (RedisError, ValidationError):
        logger.warning("商品列表缓存读取失败", exc_info=True)

    # 3、缓存未命中，从 MySQL 查询商品列表
    result = query_product_list(request, connection)

    # 4、将 MySQL 查询结果写入 Redis
    try:
        redis_client.set(
            cache_key,
            result.model_dump_json(),
            ex=PRODUCT_LIST_CACHE_TTL
        )

    except RedisError:
        logger.warning("商品列表缓存写入失败", exc_info=True)

    # 5、返回分页商品列表
    return result


#  获取商品详细的sql查询
def query_product_detail(
        id: int,
        connection: Connection
) -> ProductDetailResponse:
    with connection.cursor(DictCursor) as cursor:
        # 查询商品详情
        cursor.execute(
            "SELECT id, name, description, category_id, status FROM products WHERE id = %s",
            (id,)
        )
        product = cursor.fetchone()
        if product is None:
            return None
        return ProductDetailResponse(**product)


# 安全释放 Redis 互斥锁
def release_lock(
        redis_client: Redis,
        lock_key: str,
        lock_token: str
) -> None:
    lua_script = """
    if redis.call("GET", KEYS[1]) == ARGV[1] then
        return redis.call("DEL", KEYS[1])
    else
        return 0
    end
    """

    try:
        redis_client.eval(
            lua_script,
            1,
            lock_key,
            lock_token
        )
    except RedisError:
        logger.warning("商品详情互斥锁释放失败", exc_info=True)


# 获取商品详情服务
def get_detail(
        id: int,
        connection: Connection,
        redis_client: Redis
) -> ProductDetailResponse:
    # 1、生成商品详情缓存 Key 和互斥锁 Key
    cache_key = f"products:detail:{id}"
    lock_key = f"lock:products:detail:{id}"

    lock_token = str(uuid.uuid4())

    # 设置获取互斥锁的最大等待时间
    deadline = time.monotonic() + PRODUCT_DETAIL_LOCK_WAIT_TIMEOUT

    while True:

        # 2、查询 Redis 商品详情缓存
        try:
            cached_data = redis_client.get(cache_key)

            # 缓存命中
            if cached_data is not None:

                # 命中空值缓存
                if cached_data == PRODUCT_NULL_CACHE_VALUE:
                    raise ProductNotFoundException()

                # 命中正常缓存
                return ProductDetailResponse.model_validate_json(
                    cached_data
                )

        except RedisError:
            logger.warning("商品详情缓存读取失败", exc_info=True)

            # Redis 故障，降级查询 MySQL
            return query_product_detail(id, connection)

        except ValidationError:
            logger.warning("商品详情缓存数据校验失败", exc_info=True)

        # 3、缓存未命中，尝试获取互斥锁
        try:
            lock_acquired = redis_client.set(
                lock_key,
                lock_token,
                ex=PRODUCT_DETAIL_LOCK_TTL,
                nx=True
            )

        except RedisError:
            logger.warning("商品详情互斥锁获取失败", exc_info=True)

            # Redis 故障，降级查询 MySQL
            return query_product_detail(id, connection)

        # 3.1、未获取到互斥锁
        if not lock_acquired:

            # 获取互斥锁失败，判断是否等待超时
            if time.monotonic() >= deadline:
                # 等待超时
                raise LockAcquisitionTimeoutException()

            # 等待其他请求完成缓存重建
            # 短暂等待，再次执行循环
            time.sleep(
                min(
                    PRODUCT_DETAIL_LOCK_RETRY_INTERVAL,
                    max(0, deadline - time.monotonic())
                )
            )

            continue

        # 4、获取互斥锁成功
        try:

            # 4.1、双重检查 Redis 缓存 # 第一次查询 Redis 缓存和成功获取互斥锁之间存在时间差。在这段时间内，其他请求可能已经完成了 MySQL 查询
            try:
                cached_data = redis_client.get(cache_key)

                if cached_data is not None:

                    if cached_data == PRODUCT_NULL_CACHE_VALUE:
                        raise ProductNotFoundException()

                    return ProductDetailResponse.model_validate_json(
                        cached_data
                    )

            except (RedisError, ValidationError):
                logger.warning(
                    "商品详情缓存二次检查失败",
                    exc_info=True
                )

            # 4.2、查询 MySQL
            try:
                product = query_product_detail(id, connection)

            except ProductNotFoundException:

                # 4.3、写入空值缓存，防止缓存穿透
                try:
                    redis_client.set(
                        cache_key,
                        PRODUCT_NULL_CACHE_VALUE,
                        ex=PRODUCT_NULL_CACHE_TTL
                    )

                except RedisError:
                    logger.warning(
                        "商品空值缓存写入失败",
                        exc_info=True
                    )

                raise

            # 4.4、写入正常商品缓存
            try:
                redis_client.set(
                    cache_key,
                    product.model_dump_json(),
                    ex=PRODUCT_DETAIL_CACHE_TTL
                )

            except RedisError:
                logger.warning(
                    "商品详情缓存写入失败",
                    exc_info=True
                )

            # 4.5、返回商品详情
            return product

        finally:
            # 4.6、安全释放互斥锁
            try:
                release_lock(
                    redis_client,
                    lock_key,
                    lock_token
                )

            except RedisError:
                logger.warning(
                    "商品详情互斥锁释放失败",
                    exc_info=True
                )


# 创建商品服务
def create_product(
        request: CreateProductRequest,
        connection: Connection,
        redis_client: Redis
) -> ProductDetailResponse:
    try:
        # 1、检查商品分类是否存在
        with connection.cursor(DictCursor) as cursor:
            cursor.execute(
                "SELECT id FROM product_categories WHERE id = %s",
                (request.category_id,)
            )
            if cursor.fetchone() is None:
                raise CategoryNotFoundException()

            # 2、插入商品数据
            cursor.execute(
                "INSERT INTO products (name, description, category_id, price, stock, status) "
                "VALUES (%s, %s, %s, %s, %s, %s)",
                (request.name, request.description, request.category_id,
                 request.price, request.stock, 1)  # 默认上架状态
            )
            # 3、获取新插入商品的 ID
            product_id = cursor.lastrowid
        # 提交事务
        connection.commit()
    except Exception:
        connection.rollback()
        raise

    # 4、redis缓存中删除商品列表缓存，确保下次查询时获取最新数据
    try:
        # 获取所有商品列表缓存的key，一次性删除所有匹配的 Key，代码简洁，但 Key 数量过多时可能长时间阻塞 Redis
        keys = redis_client.keys("products:list:*")
        if keys:
            redis_client.delete(*keys)

            # 逐个删除key，降低扫描阻塞风险，但逐个删除会增加网络通信次数
            # for key in redis_client.scan_iter(
            #         match="products:list:*"
            # ):
            #     redis_client.delete(key)
    except RedisError:
        logger.warning("商品列表缓存删除失败", exc_info=True)

    return ProductDetailResponse(
        id=product_id,
        name=request.name,
        description=request.description,
        category_id=request.category_id,
        status=1
    )


# 更新商品服务
def update_product(
        id: int,
        request: UpdateProductRequest,
        connection: Connection,
        redis_client: Redis
) -> ProductDetailResponse:
    try:
        with connection.cursor(DictCursor) as cursor:
            # 1、检查商品是否存在
            cursor.execute(
                "SELECT id, name, description, category_id, status FROM products WHERE id = %s FOR UPDATE",
                (id,)
            )
            product = cursor.fetchone()
            if product is None:
                raise ProductNotFoundException()

            # 2、检查商品分类是否存在，检查请求中是否包含 category_id，如果包含则检查该分类是否存在
            if request.category_id is not None:
                cursor.execute(
                    "SELECT id FROM product_categories WHERE id = %s",
                    (request.category_id,)
                )
                if cursor.fetchone() is None:
                    raise CategoryNotFoundException()
            # 3、构建动态更新 SQL
            update_fields = []
            update_values = []

            for field, value in request.model_dump(exclude_unset=True).items():
                update_fields.append(f"{field} = %s")
                update_values.append(value)

            if not update_fields:
                connection.commit()
                # 没有需要更新的字段，直接返回当前商品详情
                return ProductDetailResponse(**product)

            update_values.append(id)  # 添加商品 ID 用于 WHERE 条件

            update_sql = f"""
                        UPDATE products
                        SET {', '.join(update_fields)}
                        WHERE id = %s
                    """

            # 4、执行更新 SQL
            cursor.execute(update_sql, update_values)

            # 4.1 查询更新后的商品详情
            cursor.execute(
                "SELECT id, name, description, category_id, status "
                "FROM products WHERE id = %s",
                (id,)
            )

            updated_product = cursor.fetchone()

            result = ProductDetailResponse(**updated_product)
            connection.commit()
    except Exception:
        connection.rollback()
        raise

    # 5、更新成功后，删除商品redis详情缓存和商品列表缓存，确保下次查询时获取最新数据
    try:
        # 5.1删除商品详情缓存
        product_cache_key = f"products:detail:{id}"
        redis_client.delete(product_cache_key)

        # 5.2删除所有商品列表缓存
        for key in redis_client.scan_iter(
                match="products:list:*",
                count=100
        ):
            redis_client.delete(key)
    except RedisError:
        logger.warning("商品缓存删除失败", exc_info=True)

    # 6、返回更新后的商品详情
    return result
