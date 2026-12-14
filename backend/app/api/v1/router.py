"""API v1 路由汇总模块，统一注册各业务子路由。"""

from fastapi import APIRouter

from app.api.v1.health import router as health_router

api_router = APIRouter()

# 注册健康检查子路由（后续新增用户、故障等路由也统一在此汇总）
api_router.include_router(health_router)
