from decimal import Decimal
from typing import Annotated

from pydantic import BaseModel, Field, StringConstraints, field_validator, ConfigDict


# 商品分类返回接口模板
class CategoryItem(BaseModel):
    id: int = Field(..., description="商品分类ID")
    name: str = Field(..., description="商品分类名称")
    parent_id: int | None = Field(None, description="父级分类ID，若为顶级分类则为null")


class ProductCategoryResponse(BaseModel):
    items: list[CategoryItem] = Field(..., description="商品分类列表")


# 创建商品品类请求的模板
class CreateProductCategoryRequest(BaseModel):
    name: Annotated[str, StringConstraints(strip_whitespace=True, min_length=1, max_length=100)] = Field(...,
                                                                                                         description="商品分类名称")
    parent_id: int | None = Field(None, gt=0, description="父级分类ID，若为顶级分类则为null")


# 创建商品品类响应的模板
class CreateProductCategoryResponse(BaseModel):
    id: int = Field(..., description="商品分类ID")
    name: str = Field(..., description="商品分类名称")
    parent_id: int | None = Field(None, description="父级分类ID，若为顶级分类则为null")


# 修改商品分类的请求模板
class UpdateProductCategoryRequest(BaseModel):
    name: Annotated[str, StringConstraints(strip_whitespace=True, min_length=1, max_length=100)] | None = Field(None,
                                                                                                                description="商品分类名称")
    parent_id: int | None = Field(None, gt=0, description="父级分类ID，若为顶级分类则为null")

    @field_validator("name")
    @classmethod
    def reject_null_name(cls, value):
        # 名称可以省略，但不能显式传 null
        if value is None:
            raise ValueError("商品分类名称不能为 null")
        return value


# 修改商品分类的响应模板
class UpdateProductCategoryResponse(BaseModel):
    id: int
    name: str
    parent_id: int | None


# 获取分页商品列表的请求模板，参数从 URL 查询字符串传入
class GetProductListRequest(BaseModel):
    model_config = ConfigDict(extra="forbid")  # 没有的字段会被拒绝，避免用户传入无效参数，不写这个默认extra="ignore"，会忽略掉没有的字段

    page: int = Field(default=1, ge=1, description="页码")
    page_size: int = Field(default=10, ge=1, le=100, description="每页数量")
    category_id: int | None = Field(None, description="商品分类ID")
    keyword: str | None = Field(None, description="商品关键词")


# 商品列表项的响应模板，仅包含列表展示字段
class ProductListItem(BaseModel):
    id: int = Field(..., description="商品ID")
    name: str = Field(..., description="商品名称")
    category_id: int = Field(..., description="所属分类ID")
    price: Decimal = Field(..., ge=0, max_digits=10, decimal_places=2, description="商品价格，JSON 中以字符串返回")
    stock: int = Field(..., ge=0, description="库存数量")


# 商品详情响应模板
class ProductDetailResponse(BaseModel):
    id: int = Field(..., description="商品ID")
    name: str = Field(..., description="商品名称")
    description: str = Field(..., description="商品描述")
    category_id: int = Field(..., description="所属分类ID")
    status: int = Field(..., description="商品状态")


# 添加商品请求模板
class CreateProductRequest(BaseModel):
    name: Annotated[str, StringConstraints(strip_whitespace=True, min_length=1, max_length=100)] = Field(...,
                                                                                                         description="商品名称")
    description: Annotated[str, StringConstraints(strip_whitespace=True, min_length=1, max_length=1000)] = Field(...,
                                                                                                                 description="商品描述")
    category_id: int = Field(..., gt=0, description="所属分类ID")
    price: Decimal = Field(..., ge=0, max_digits=10, decimal_places=2, description="商品价格，JSON 中以字符串传入")
    stock: int = Field(..., ge=0, description="库存数量")
    status: int = Field(..., description="商品状态")

# 修改商品请求模板
class UpdateProductRequest(BaseModel):
    name: Annotated[str, StringConstraints(strip_whitespace=True, min_length=1, max_length=100)] | None = Field(None,
                                                                                                                description="商品名称")
    description: Annotated[str, StringConstraints(strip_whitespace=True, min_length=1, max_length=1000)] | None = Field(None,
                                                                                                                 description="商品描述")
    category_id: int | None = Field(None, gt=0, description="所属分类ID")

    status: int | None = Field(None, description="商品状态")
