from fastapi import APIRouter

from src.api.v1.endpoints import auth, user, health, product, inventory, orders

api_router = APIRouter()

# 健康检查
api_router.include_router(
    health.router,
    tags=["健康检查"]
)

# 身份认证
api_router.include_router(
    auth.router,
    prefix="/auth",
    tags=["身份认证"]
)

# 用户管理
api_router.include_router(
    user.router,
    prefix="/users",
    tags=["用户管理"]
)

# 商品的spu和sku管理
api_router.include_router(
    product.router,
    tags=["商品管理"]
)

# 库存与购物车管理
api_router.include_router(
    inventory.router,
    tags=["库存与购物车"]
)

# 订单管理
api_router.include_router(
    orders.router,
    prefix="/orders",
    tags=["订单管理"]
)
