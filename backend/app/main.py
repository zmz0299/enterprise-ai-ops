"""企业级智能 IT 运维平台 FastAPI 应用入口。"""

from fastapi import FastAPI

# 服务标识名称，用于健康检查与接口元数据返回
SERVICE_NAME = "enterprise-ai-ops"

app = FastAPI(
    title="Enterprise AI Operations & Incident Management Platform",
    description="企业级智能 IT 运维与故障处理平台后端 API。",
    version="0.1.0",
)


@app.get("/", summary="根路径入口")
async def read_root() -> dict[str, str]:
    """返回服务基础欢迎信息与接口文档入口。"""
    return {
        "message": "Welcome to Enterprise AI Operations & Incident Management Platform",
        "service": SERVICE_NAME,
        "docs": "/docs",
    }


@app.get("/health", summary="健康检查")
async def health_check() -> dict[str, str]:
    """返回服务运行状态，供存活探针与监控检查使用。"""
    return {
        "status": "ok",
        "service": SERVICE_NAME,
    }
