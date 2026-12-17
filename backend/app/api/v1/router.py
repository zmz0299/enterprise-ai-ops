"""API v1 路由汇总模块，统一注册各业务子路由。"""

from fastapi import APIRouter

from app.api.v1.auth import router as auth_router
from app.api.v1.health import router as health_router
from app.api.v1.users import router as users_router
from app.api.v1.incidents import router as incidents_router

api_router = APIRouter()

# 注册健康检查、用户认证、管理员用户管理与故障管理子路由
api_router.include_router(health_router)
api_router.include_router(auth_router)
api_router.include_router(users_router)
api_router.include_router(incidents_router)
