from fastapi import APIRouter

from src.core.response import ApiResponse, success

router = APIRouter(tags=["Health"])


@router.get("/health", response_model=ApiResponse[None], summary="检查服务是否正常运行", )
async def health():
    return success(message="服务运行正常")
