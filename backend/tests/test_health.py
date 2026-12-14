"""根路径、健康检查与 OpenAPI 文档的基础自动化测试。"""

from fastapi.testclient import TestClient

from app.core.config import Settings, get_settings
from app.main import app

# 创建基于内存调用的测试客户端，无需真正监听端口
client = TestClient(app)


def test_read_root() -> None:
    """测试 GET / 正常返回 200 及符合 RootResponse 结构的 JSON。"""
    response = client.get("/")
    current_settings = get_settings()

    assert response.status_code == 200
    assert response.json() == {
        "message": "Welcome to Enterprise AI Operations & Incident Management Platform",
        "service": current_settings.service_name,
        "environment": current_settings.app_env,
        "docs": "/docs",
    }


def test_health_check() -> None:
    """测试根路径 GET /health 正常返回 200 和预期健康检查 JSON。"""
    response = client.get("/health")
    current_settings = get_settings()

    assert response.status_code == 200
    assert response.json() == {
        "status": "ok",
        "service": current_settings.service_name,
    }


def test_health_check_v1() -> None:
    """测试版本化路由 GET /api/v1/health 正常返回 200 和预期 JSON。"""
    response = client.get("/api/v1/health")
    current_settings = get_settings()

    assert response.status_code == 200
    assert response.json() == {
        "status": "ok",
        "service": current_settings.service_name,
    }


def test_openapi_schema_contains_health_models() -> None:
    """测试 OpenAPI 文档中正确注册了 Pydantic 响应模型。"""
    response = client.get("/openapi.json")

    assert response.status_code == 200
    schemas = response.json()["components"]["schemas"]
    assert "RootResponse" in schemas
    assert "HealthResponse" in schemas


def test_health_route_supports_settings_dependency_override() -> None:
    """测试通过依赖注入覆盖配置后，接口能返回自定义服务名。"""
    custom_settings = Settings(_env_file=None, service_name="custom-ai-ops")
    app.dependency_overrides[get_settings] = lambda: custom_settings
    try:
        response = client.get("/api/v1/health")
        assert response.status_code == 200
        assert response.json() == {
            "status": "ok",
            "service": "custom-ai-ops",
        }
    finally:
        # 无论测试成败都必须清理依赖覆盖，避免污染其他测试用例
        app.dependency_overrides.clear()


def test_unknown_route_returns_404() -> None:
    """测试访问不存在的路由时返回 404 状态码。"""
    response = client.get("/non-existent-route")

    assert response.status_code == 404
