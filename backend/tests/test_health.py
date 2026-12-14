"""根路径与健康检查接口的基础自动化测试。"""

from fastapi.testclient import TestClient

from app.main import app

# 创建基于内存调用的测试客户端，无需真正监听端口
client = TestClient(app)


def test_read_root() -> None:
    """测试 GET / 正常返回 200 和基础服务信息。"""
    response = client.get("/")

    assert response.status_code == 200
    assert response.json() == {
        "message": "Welcome to Enterprise AI Operations & Incident Management Platform",
        "service": "enterprise-ai-ops",
        "docs": "/docs",
    }


def test_health_check() -> None:
    """测试 GET /health 正常返回 200 和预期健康检查 JSON。"""
    response = client.get("/health")

    assert response.status_code == 200
    assert response.json() == {
        "status": "ok",
        "service": "enterprise-ai-ops",
    }


def test_unknown_route_returns_404() -> None:
    """测试访问不存在的路由时返回 404 状态码。"""
    response = client.get("/non-existent-route")

    assert response.status_code == 404
