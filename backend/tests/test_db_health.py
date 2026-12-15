"""数据库连通性健康检查接口的自动化测试。"""

from collections.abc import Generator

from fastapi.testclient import TestClient
from sqlalchemy.exc import OperationalError

from app.core.config import get_settings
from app.db.session import get_db
from app.main import app

client = TestClient(app)


class _BrokenSession:
    """用于模拟数据库连接异常的假会话对象。"""

    def execute(self, *_args: object, **_kwargs: object) -> None:
        """执行任意查询时主动抛出数据库操作异常。"""
        raise OperationalError("SELECT 1", {}, Exception("模拟数据库连接中断"))


def test_database_health_check_connected() -> None:
    """测试数据库正常运行时，GET /api/v1/health/db 返回 200 及连通状态。"""
    response = client.get("/api/v1/health/db")
    current_settings = get_settings()

    assert response.status_code == 200
    assert response.json() == {
        "status": "ok",
        "service": current_settings.service_name,
        "database": "connected",
    }


def test_database_health_check_returns_503_on_db_error() -> None:
    """测试数据库不可用时，GET /api/v1/health/db 优雅返回 503 而非 500 崩溃。"""

    def override_get_db() -> Generator[_BrokenSession, None, None]:
        """临时替换数据库依赖，返回会抛异常的假会话。"""
        yield _BrokenSession()

    app.dependency_overrides[get_db] = override_get_db
    try:
        response = client.get("/api/v1/health/db")
        assert response.status_code == 503
        assert response.json() == {"detail": "数据库连接失败"}
    finally:
        # 确保清理依赖覆盖，防止影响后续测试
        app.dependency_overrides.clear()
