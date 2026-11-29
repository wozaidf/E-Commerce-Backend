import logging

from fastapi import FastAPI, Request
from fastapi.exceptions import RequestValidationError
from fastapi.responses import JSONResponse
from starlette.exceptions import HTTPException

from src.core.business_exceptions  import BusinessException
from src.core.error_codes import ErrorCode
from src.core.response import error

logger = logging.getLogger(__name__)


# 1. 业务异常处理
async def business_exception_handler(request: Request, exc: BusinessException):
    return JSONResponse(
        status_code=exc.status_code,
        content=error(
            code=exc.code,
            message=exc.message
        ).model_dump(mode="json"),
        headers={"WWW-Authenticate": "Bearer"}
        if exc.status_code == 401 else None
    )


# 2. 请求参数校验异常处理
async def validation_exception_handler(
        request: Request,
        exc: RequestValidationError
):
    errors = [
        {
            "field": ".".join(str(i) for i in err["loc"]),
            "message": err["msg"]
        }
        for err in exc.errors()
    ]

    return JSONResponse(
        status_code=422,
        content=error(
            code=ErrorCode.VALIDATION_ERROR,
            message="请求参数校验失败",
            data=errors
        ).model_dump(mode="json")
    )


# 3. HTTP 异常处理
async def http_exception_handler(
        request: Request,
        exc: HTTPException
):
    return JSONResponse(
        status_code=exc.status_code,
        content=error(
            code=ErrorCode.HTTP_ERROR,
            message=str(exc.detail)
        ).model_dump(mode="json"),
        headers=exc.headers
    )


# 4. 未知系统异常处理
async def global_exception_handler(
        request: Request,
        exc: Exception
):
    logger.error(
        "系统异常: %s %s",
        request.method,
        request.url.path,
        exc_info=exc
    )

    return JSONResponse(
        status_code=500,
        content=error(
            code=ErrorCode.INTERNAL_ERROR,
            message="服务器内部错误"
        ).model_dump(mode="json")
    )


# 5. 注册所有异常处理器
def register_exception_handlers(app: FastAPI):
    app.add_exception_handler(
        BusinessException,
        business_exception_handler
    )

    app.add_exception_handler(
        RequestValidationError,
        validation_exception_handler
    )

    app.add_exception_handler(
        HTTPException,
        http_exception_handler
    )

    app.add_exception_handler(
        Exception,
        global_exception_handler
    )
