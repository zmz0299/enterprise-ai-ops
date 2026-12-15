"""API v1 路由汇总模块，统一注册各业务子路由。"""

from fastapi import APIRouter

from app.api.v1.auth import router as auth_router
from app.api.v1.health import router as health_router

api_router = APIRouter()

# 注册健康检查与用户认证子路由
api_router.include_router(health_router)
api_router.include_router(auth_router)
