from src.core.error_codes import ErrorCode
from fastapi import status


# 业务异常的父类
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


class ProductNotFoundException(BusinessException):

    def __init__(self):
        super().__init__(
            code=ErrorCode.PRODUCT_NOT_FOUND,
            message="商品不存在",
            status_code=404
        )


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
