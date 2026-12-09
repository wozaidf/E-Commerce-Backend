from typing import Annotated

from pydantic import BaseModel, Field, StringConstraints


# 用户创建订单返回模板
class OrderResponse(BaseModel):
    id: int = Field(..., description="ID")
    order_no: str = Field(..., description="订单号")
    status: str = Field(..., description="订单状态")
    amount: float = Field(..., description="订单金额")
    expires_at: str = Field(..., description="订单支付截止时间")

# 用户创建订单请求模板
class OrderItem(BaseModel):
    product_id: int = Field(..., description="商品ID")
    quantity: int = Field(..., description="购买数量")

class OrderRequest(BaseModel):
    items: Annotated[list[OrderItem], Field(..., description="订单商品列表")] = Field(..., description="订单商品列表")


# 用户取消订单接口的返回模板
class CancelOrderResponse(BaseModel):
    id: int = Field(..., description="ID")
    status: str = Field(..., description="订单状态")