from decimal import Decimal
from typing import Annotated

from pydantic import BaseModel, Field, StringConstraints, field_validator, ConfigDict


# 管理员库存调整请求模板
class AdjustInventoryRequest(BaseModel):
    delta: int = Field(..., description="库存调整数量，正数表示增加，负数表示减少")
    reason: Annotated[str, StringConstraints(strip_whitespace=True, min_length=1, max_length=255)] = Field(..., description="调整原因")

# 管理员库存调整响应模板
class AdjustInventoryResponse(BaseModel):
    product_id: int = Field(..., description="商品ID")
    stock: int = Field(..., description="调整后的库存数量")