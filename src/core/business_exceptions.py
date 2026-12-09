# 自定义业务异常
from src.core.error_codes import ErrorCode
from fastapi import status


# 业务异常的父类（自定义业务异常类，然后让fastapi自己管控异常：检测到异常原型是BusinessException就用下面的异常返回模板）
# 为啥要自己定义异常返回模板：因为可以自定义为json格式异常返回模板
class BusinessException(Exception):

    def __init__(
            self,
            code: int,
            message: str,
            status_code: int = 400
    ):
        self.code = code
        self.message = message
        self.status_code = status_code

        super().__init__(message)



# 定义常用的业务异常（如何抛出这个错误？）

# 用户已存在异常
class UserAlreadyExistsException(BusinessException):

    def __init__(self):
        super().__init__(
            code=ErrorCode.USER_ALREADY_EXISTS,
            message="用户已存在",
            status_code=status.HTTP_409_CONFLICT
        )

# 登录凭据错误异常（用户名不存在或密码错误）
class InvalidCredentialsException(BusinessException):

    def __init__(self):
        super().__init__(
            code=ErrorCode.INVALID_CREDENTIALS,
            message="用户名或密码错误",
            status_code=status.HTTP_401_UNAUTHORIZED
        )

# 刷新令牌过期异常
class RefreshTokenExpiredException(BusinessException):

    def __init__(self):
        super().__init__(
            code=ErrorCode.REFRESH_TOKEN_EXPIRED,
            message="刷新令牌已过期，请重新登录",
            status_code=status.HTTP_401_UNAUTHORIZED
        )

# 访问令牌过期异常
class AccessTokenExpiredException(BusinessException):

    def __init__(self):
        super().__init__(
            code=ErrorCode.ACCESS_TOKEN_EXPIRED,
            message="访问令牌已过期，请刷新令牌",
            status_code=status.HTTP_401_UNAUTHORIZED
        )


# 无效令牌异常
class InvalidTokenException(BusinessException):

    def __init__(self):
        super().__init__(
            code=ErrorCode.INVALID_TOKEN,
            message="无效的令牌",
            status_code=status.HTTP_401_UNAUTHORIZED
        )



class CategoryNotFoundException(BusinessException):
    def __init__(self):
        super().__init__(
            code=ErrorCode.CATEGORY_NOT_FOUND,
            message="商品分类不存在",
            status_code=404,
        )


class CategoryAlreadyExistsException(BusinessException):
    def __init__(self):
        super().__init__(
            code=ErrorCode.CATEGORY_ALREADY_EXISTS,
            message="同一父分类下已存在该名称的分类",
            status_code=409,
        )

# 商品不存在
class ProductNotFoundException(BusinessException):

    def __init__(self):
        super().__init__(
            code=ErrorCode.PRODUCT_NOT_FOUND,
            message="商品不存在",
            status_code=404
        )


class ProductDetailBusyException(BusinessException):
    def __init__(self):
        super().__init__(
            code=ErrorCode.PRODUCT_DETAIL_BUSY,
            message="商品详情查询繁忙，请稍后重试",
            status_code=status.HTTP_503_SERVICE_UNAVAILABLE,
        )


# 商品库存不足
class InsufficientStockException(BusinessException):

    def __init__(self):
        super().__init__(
            code=ErrorCode.INSUFFICIENT_STOCK,
            message="商品库存不足",
            status_code=409
        )


class UnauthorizedException(BusinessException):

    def __init__(self):
        super().__init__(
            code=ErrorCode.UNAUTHORIZED,
            message="用户未登录或登录已失效",
            status_code=401
        )


class ForbiddenException(BusinessException):

    def __init__(self):
        super().__init__(
            code=ErrorCode.FORBIDDEN,
            message="没有操作权限",
            status_code=403
        )


# 用户不存在异常
class UserNotFoundException(BusinessException):
    def __init__(self):
        super().__init__(
            code=ErrorCode.USER_NOT_FOUND,
            message="用户不存在",
            status_code=404,
        )

# 父级id不能是自身或自己的下级分类异常
class InvalidCategoryHierarchyException(BusinessException):
    def __init__(self):
        super().__init__(
            code=ErrorCode.INVALID_CATEGORY_HIERARCHY,
            message="父分类不能是自身或自己的下级分类",
            status_code=400,
        )

# 互斥锁获取失败
class LockAcquisitionTimeoutException(BusinessException):
    def __init__(self):
        super().__init__(
            code=ErrorCode.LOCK_ACQUISITION_TIMEOUT,
            message="获取互斥锁超时",
            status_code=503,
        )


# 商品未上架
class ProductNotOnSaleException(BusinessException):
    def __init__(self):
        super().__init__(
            code=ErrorCode.NOT_ON_SALE,
            message="商品未上架",
            status_code=503,
        )

# 订单详细没有找到
class OrderItemsNotFoundException(BusinessException):
    def __init__(self):
        super().__init__(
            code=ErrorCode.NOT_ON_SALE,
            message="订单详细没有找到",
            status_code=503,
        )

# 订单未找到
class OrderNotFoundException(BusinessException):
    def __init__(self):
        super().__init__(
            code=ErrorCode.NOT_ON_SALE,
            message="订单未找到",
            status_code=503,
        )

# 库存释放失败异常
class InventoryReleaseException(BaseException):
    def __init__(self):
        super().__init__(
            code=ErrorCode.NOT_ON_SALE,
            message="库存释放失败异常",
            status_code=503,
        )

# 订单状态冲突异常
class OrderStatusConflictException(BaseException):
    def __init__(self):
        super().__init__(
            code=ErrorCode.NOT_ON_SALE,
            message="订单状态冲突异常",
            status_code=503,
        )