from pymysql import Connection
from redis import Redis,RedisError
from pymysql.cursors import DictCursor
from src.schemas.product import GetProductListRequest, ProductListItem
from src.schemas.user import PageResponse
from pydantic import ValidationError
import json
import hashlib

from src.core.business_exceptions import CategoryNotFoundException, CategoryAlreadyExistsException, \
    InvalidCategoryHierarchyException

from src.schemas.product import CategoryItem, ProductCategoryResponse, CreateProductCategoryRequest, \
    CreateProductCategoryResponse, UpdateProductCategoryRequest, UpdateProductCategoryResponse

import logging
logger = logging.getLogger(__name__)

PRODUCT_LIST_CACHE_TTL = 300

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
        connection: Connection) -> UpdateProductCategoryResponse:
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
                SELECT p.*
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


# 生成用于查询 Redis 的 Key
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