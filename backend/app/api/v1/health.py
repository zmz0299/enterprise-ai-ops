"""API v1 健康检查路由模块。"""

from fastapi import APIRouter, Depends

from app.core.config import Settings, get_settings
from app.schemas.health import HealthResponse

# 创建独立的健康检查子路由，并在文档中归类到“健康检查”分组
router = APIRouter(tags=["健康检查"])


@router.get(
    "/health",
    response_model=HealthResponse,
    summary="v1 健康检查",
)
async def health_check_v1(
    settings: Settings = Depends(get_settings),
) -> HealthResponse:
    """返回服务运行状态，供业务接口与监控系统探活使用。"""
    return HealthResponse(
        status="ok",
        service=settings.service_name,
    )
