from fastapi import APIRouter, status, Depends, Query
from src.schemas.user import PageResponse
from src.core.response import ApiResponse, success
from src.schemas.product import (
    ProductCategoryResponse, CreateProductCategoryRequest,
    CreateProductCategoryResponse, UpdateProductCategoryRequest,
    UpdateProductCategoryResponse, GetProductListRequest,
    ProductListItem, ProductDetailResponse, CreateProductRequest,
    UpdateProductRequest,

)
from pymysql import Connection
from redis import Redis
from typing import Annotated
from src.db.mysql import get_connection
from src.db.redis import get_redis
from src.services.product import (
    list_product_categories, create_category,
    update_category, get_product_list,
    get_detail, create_product,
    update_product

)
from src.core.dependencies import require_admin

router = APIRouter(tags=["商品管理"])


# 获取商品列表
@router.get("/categories", status_code=status.HTTP_200_OK, response_model=ApiResponse[ProductCategoryResponse])
def get_product_categories(connection: Annotated[Connection, Depends(get_connection)]):
    return success(data=list_product_categories(connection))


# 创建商品分类
@router.post("/categories", status_code=status.HTTP_201_CREATED,
             response_model=ApiResponse[CreateProductCategoryResponse],
             dependencies=[Depends(require_admin)]
             )
def create_product_category(
        request: CreateProductCategoryRequest,
        connection: Annotated[Connection, Depends(get_connection)],
):
    return success(data=create_category(request, connection))


# 修改商品分类
@router.patch("/categories/{id}", status_code=status.HTTP_200_OK,
              response_model=ApiResponse[UpdateProductCategoryResponse])
def update_product_category(
        id: int,
        request: UpdateProductCategoryRequest,
        connection: Annotated[Connection, Depends(get_connection)],
):
    return success(data=update_category(id, request, connection))


# 获取分页商品列表
@router.get(
    "/products",
    status_code=status.HTTP_200_OK,
    response_model=ApiResponse[PageResponse[ProductListItem]],
)
def get_products(
        request: Annotated[GetProductListRequest, Query()],
        connection: Annotated[Connection, Depends(get_connection)],
        redis_client: Annotated[Redis, Depends(get_redis)]  # 获取 Redis 客户端
):
    return success(data=get_product_list(request, connection, redis_client))


# 商品详情接口
@router.get(
    "/products/{id}",
    status_code=status.HTTP_200_OK,
    response_model=ApiResponse[ProductDetailResponse],
)
def get_product_detail(
        id: int,
        connection: Annotated[Connection, Depends(get_connection)],
        redis_client: Annotated[Redis, Depends(get_redis)]  # 获取 Redis 客户端
):
    return success(data=get_detail(id, connection, redis_client))


# 管理员添加商品
@router.post(
    "/products",
    status_code=status.HTTP_201_CREATED,
    response_model=ApiResponse[ProductDetailResponse],
    dependencies=[Depends(require_admin)]
)
def create_product_detail(
        request: CreateProductRequest,
        connection: Annotated[Connection, Depends(get_connection)],
        redis_client: Annotated[Redis, Depends(get_redis)]
):
    return success(data=create_product(request, connection, redis_client))


# 管理员修改商品
@router.patch(
    "/products/{id}",
    status_code=status.HTTP_200_OK,
    response_model=ApiResponse[ProductDetailResponse],
    dependencies=[Depends(require_admin)]
)
def update_product_detail(
        id: int,
        request: UpdateProductRequest,
        connection: Annotated[Connection, Depends(get_connection)],
        redis_client: Annotated[Redis, Depends(get_redis)]
):
    return success(data=update_product(id, request, connection, redis_client))
