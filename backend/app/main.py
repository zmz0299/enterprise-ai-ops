"""企业级智能 IT 运维平台 FastAPI 应用入口。"""

from fastapi import Depends, FastAPI
from fastapi.middleware.cors import CORSMiddleware

from app.api.v1.router import api_router
from app.core.config import Settings, get_settings
from app.schemas.health import HealthResponse, RootResponse

# 启动阶段加载全局配置，用于初始化应用元信息、跨域白名单与路由前缀
settings = get_settings()

app = FastAPI(
    title=settings.app_name,
    description="企业级智能 IT 运维与故障处理平台后端 API。",
    version="0.1.0",
    debug=settings.debug,
)

# 注册 CORS 中间件，放行前端开发服务器（如 http://localhost:5173）跨域调用后端接口
app.add_middleware(
    CORSMiddleware,
    allow_origins=settings.cors_origin_list,
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# 挂载 v1 版本业务路由（统一前缀如 /api/v1）
app.include_router(api_router, prefix=settings.api_v1_prefix)


@app.get(
    "/",
    response_model=RootResponse,
    tags=["基础入口"],
    summary="根路径入口",
)
async def read_root(
    current_settings: Settings = Depends(get_settings),
) -> RootResponse:
    """返回服务基础欢迎信息、运行环境与接口文档入口。"""
    return RootResponse(
        message="Welcome to Enterprise AI Operations & Incident Management Platform",
        service=current_settings.service_name,
        environment=current_settings.app_env,
        docs="/docs",
    )


@app.get(
    "/health",
    response_model=HealthResponse,
    tags=["健康检查"],
    summary="根路径健康检查",
)
async def health_check(
    current_settings: Settings = Depends(get_settings),
) -> HealthResponse:    
    """返回服务运行状态，保留根路径探活接口以便容器与负载均衡检查。"""
    return HealthResponse(
        status="ok",
        service=current_settings.service_name,
    )
