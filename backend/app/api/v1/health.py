"""API v1 健康检查路由模块。"""

from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy import text
from sqlalchemy.exc import SQLAlchemyError
from sqlalchemy.orm import Session

from app.core.config import Settings, get_settings
from app.db.session import get_db
from app.schemas.health import DatabaseHealthResponse, HealthResponse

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
    """返回服务运行状态（存活检查），供监控系统快速探活使用。"""
    return HealthResponse(
        status="ok",
        service=settings.service_name,
    )


@router.get(
    "/health/db",
    response_model=DatabaseHealthResponse,
    summary="数据库连通性检查",
)
def health_check_db(
    db: Session = Depends(get_db),
    settings: Settings = Depends(get_settings),
) -> DatabaseHealthResponse:
    """执行轻量查询验证 PostgreSQL 连通性（就绪检查），异常时返回 503。"""
    try:
        # 向数据库发送最轻量的探活查询
        db.execute(text("SELECT 1"))
    except SQLAlchemyError as exc:
        raise HTTPException(
            status_code=status.HTTP_503_SERVICE_UNAVAILABLE,
            detail="数据库连接失败",
        ) from exc

    return DatabaseHealthResponse(
        status="ok",
        service=settings.service_name,
        database="connected",
    )
