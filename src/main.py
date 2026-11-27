from contextlib import asynccontextmanager
from starlette.concurrency import run_in_threadpool
from src.core.database import init_database

from fastapi import FastAPI
from src.core.exception_handlers import register_exception_handlers

from src.api.v1.router import api_router


# FastAPI 生命周期管理器:主要用于控制 FastAPI 应用在启动时执行什么操作，以及关闭时执行什么操作。
@asynccontextmanager
async def lifespan(app: FastAPI):
    await run_in_threadpool(init_database)
    yield


# 实例化FastAPI
app = FastAPI(
    title="E-Commerce-Backend",
    version="1.0.0",
    debug=False,
    lifespan=lifespan
)

# 注册路由
app.include_router(api_router, prefix="/api/v1")
# 注册异常处理器
register_exception_handlers(app)
