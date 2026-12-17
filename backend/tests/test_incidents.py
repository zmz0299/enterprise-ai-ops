"""IT 故障 CRUD 与数据级权限隔离的自动化测试。"""

import uuid
from collections.abc import Generator

import pytest
from fastapi.testclient import TestClient
from sqlalchemy.orm import Session

from app.core.security import create_access_token, hash_password
from app.db.session import engine, get_db
from app.main import app
from app.models.user import User, UserRole
from app.repositories.user_repository import UserRepository

user_repo = UserRepository()


@pytest.fixture()
def db_session() -> Generator[Session, None, None]:
    """提供带 Savepoint 事务回滚隔离的数据库会话，确保测试不留脏数据。"""
    connection = engine.connect()
    transaction = connection.begin()
    session = Session(
        bind=connection,
        join_transaction_mode="create_savepoint",
    )
    try:
        yield session
    finally:
        session.close()
        transaction.rollback()
        connection.close()


@pytest.fixture()
def client(db_session: Session) -> Generator[TestClient, None, None]:
    """提供绑定到隔离测试会话的 FastAPI 测试客户端。"""

    def override_get_db() -> Generator[Session, None, None]:
        yield db_session

    app.dependency_overrides[get_db] = override_get_db
    try:
        yield TestClient(app)
    finally:
        app.dependency_overrides.clear()


def _create_user_with_headers(
    db: Session,
    *,
    email: str,
    full_name: str,
    role: UserRole,
) -> tuple[User, dict[str, str]]:
    """辅助函数：创建指定角色用户并返回对应的 Bearer 认证请求头。"""
    user = user_repo.create(
        db,
        email=email,
        password_hash=hash_password("StrongPassword123!"),
        full_name=full_name,
        role=role,
    )
    token = create_access_token(subject=str(user.id), role=user.role)
    return user, {"Authorization": f"Bearer {token}"}


def test_create_incident_without_token_returns_401(client: TestClient) -> None:
    """测试未登录用户提交故障被拦截并返回 401。"""
    response = client.post(
        "/api/v1/incidents",
        json={
            "title": "ERP 系统无法登录",
            "description": "点击登录按钮后一直提示连接超时",
        },
    )
    assert response.status_code == 401


def test_employee_can_create_and_view_own_incident(
    client: TestClient,
    db_session: Session,
) -> None:
    """测试普通员工可提交故障、自动生成 INC 单号并查看自己的故障详情。"""
    employee, emp_headers = _create_user_with_headers(
        db_session,
        email="emp-a@corp.com",
        full_name="员工A",
        role=UserRole.EMPLOYEE,
    )

    create_resp = client.post(
        "/api/v1/incidents",
        headers=emp_headers,
        json={
            "title": "ERP 系统无法登录",
            "description": "今天上午起 ERP 登录页面一直提示连接超时",
            "service_name": "erp-service",
            "severity": "high",
        },
    )
    assert create_resp.status_code == 201
    created = create_resp.json()
    assert created["incident_no"].startswith("INC-")
    assert created["title"] == "ERP 系统无法登录"
    assert created["service_name"] == "erp-service"
    assert created["severity"] == "high"
    assert created["status"] == "open"
    assert created["created_by"] == str(employee.id)
    assert created["assigned_to"] is None

    # 员工可查看自己刚提交的故障详情
    detail_resp = client.get(
        f"/api/v1/incidents/{created['id']}",
        headers=emp_headers,
    )
    assert detail_resp.status_code == 200
    assert detail_resp.json()["id"] == created["id"]


def test_employee_only_sees_own_incidents_and_cannot_view_others(
    client: TestClient,
    db_session: Session,
) -> None:
    """测试数据级权限隔离：员工列表仅见自己提交的故障，越权看他人详情返回 403。"""
    _, emp_a_headers = _create_user_with_headers(
        db_session,
        email="iso-a@corp.com",
        full_name="员工A",
        role=UserRole.EMPLOYEE,
    )
    _, emp_b_headers = _create_user_with_headers(
        db_session,
        email="iso-b@corp.com",
        full_name="员工B",
        role=UserRole.EMPLOYEE,
    )

    inc_a = client.post(
        "/api/v1/incidents",
        headers=emp_a_headers,
        json={"title": "A的VPN断线", "description": "办公网 VPN 反复掉线无法重连"},
    ).json()
    inc_b = client.post(
        "/api/v1/incidents",
        headers=emp_b_headers,
        json={"title": "B的邮件发不出", "description": "内部邮箱客户端一直报错 500"},
    ).json()

    # 员工 A 查询列表只能看到自己的 1 条
    list_a = client.get("/api/v1/incidents", headers=emp_a_headers)
    assert list_a.status_code == 200
    assert list_a.json()["total"] == 1
    assert list_a.json()["items"][0]["id"] == inc_a["id"]

    # 员工 A 试图直接访问员工 B 的故障详情 -> 403
    forbidden_resp = client.get(
        f"/api/v1/incidents/{inc_b['id']}",
        headers=emp_a_headers,
    )
    assert forbidden_resp.status_code == 403


def test_engineer_can_view_all_incidents_with_filters_and_pagination(
    client: TestClient,
    db_session: Session,
) -> None:
    """测试运维工程师可查看全公司故障，并支持 severity 筛选与分页参数。"""
    _, emp_headers = _create_user_with_headers(
        db_session,
        email="filter-emp@corp.com",
        full_name="提单员工",
        role=UserRole.EMPLOYEE,
    )
    _, eng_headers = _create_user_with_headers(
        db_session,
        email="filter-eng@corp.com",
        full_name="值班运维",
        role=UserRole.ENGINEER,
    )

    # 先记录测试前数据库已有的基线总数，避免本地手动创建的真实数据干扰断言
    before_total = client.get("/api/v1/incidents", headers=eng_headers).json()["total"]
    before_critical = client.get(
        "/api/v1/incidents?severity=critical&status=open",
        headers=eng_headers,
    ).json()["total"]

    critical_incident = client.post(
        "/api/v1/incidents",
        headers=emp_headers,
        json={
            "title": "数据库连接池耗尽",
            "description": "核心订单库报连接超时，接口全部返回 500",
            "severity": "critical",
        },
    ).json()
    client.post(
        "/api/v1/incidents",
        headers=emp_headers,
        json={
            "title": "打印机离线",
            "description": "三楼公共打印机无法打印文档",
            "severity": "low",
        },
    )

    # 查全部 + 分页 limit=1（总数应在原有基线上增加 2 条）
    paged = client.get("/api/v1/incidents?skip=0&limit=1", headers=eng_headers)
    assert paged.status_code == 200
    assert paged.json()["total"] == before_total + 2
    assert len(paged.json()["items"]) == 1

    # 按严重等级筛选 critical（应增加 1 条且包含刚创建的致命故障）
    filtered = client.get(
        "/api/v1/incidents?severity=critical&status=open",
        headers=eng_headers,
    )
    assert filtered.status_code == 200
    assert filtered.json()["total"] == before_critical + 1
    filtered_ids = {item["id"] for item in filtered.json()["items"]}
    assert critical_incident["id"] in filtered_ids


def test_employee_cannot_update_incident_returns_403(
    client: TestClient,
    db_session: Session,
) -> None:
    """测试普通员工无权修改故障状态或指派人，返回 403。"""
    _, emp_headers = _create_user_with_headers(
        db_session,
        email="no-upd@corp.com",
        full_name="普通员工",
        role=UserRole.EMPLOYEE,
    )
    incident = client.post(
        "/api/v1/incidents",
        headers=emp_headers,
        json={"title": "内网API超时", "description": "查询报表接口超过 30 秒无响应"},
    ).json()

    resp = client.patch(
        f"/api/v1/incidents/{incident['id']}",
        headers=emp_headers,
        json={"status": "resolved"},
    )
    assert resp.status_code == 403


def test_engineer_can_update_incident_status_and_assignee(
    client: TestClient,
    db_session: Session,
) -> None:
    """测试运维工程师可更新状态、诊断摘要、指派处理人以及显式取消指派。"""
    _, emp_headers = _create_user_with_headers(
        db_session,
        email="upd-emp@corp.com",
        full_name="员工",
        role=UserRole.EMPLOYEE,
    )
    engineer, eng_headers = _create_user_with_headers(
        db_session,
        email="upd-eng@corp.com",
        full_name="运维工程师",
        role=UserRole.ENGINEER,
    )
    incident = client.post(
        "/api/v1/incidents",
        headers=emp_headers,
        json={"title": "服务器CPU飙升", "description": "监控告警显示 CPU 持续 98%"},
    ).json()

    # 工程师接单并更新状态与诊断摘要
    updated = client.patch(
        f"/api/v1/incidents/{incident['id']}",
        headers=eng_headers,
        json={
            "status": "investigating",
            "assigned_to": str(engineer.id),
            "diagnosis_summary": "初步怀疑定时批处理任务死循环",
        },
    )
    assert updated.status_code == 200
    body = updated.json()
    assert body["status"] == "investigating"
    assert body["assigned_to"] == str(engineer.id)
    assert body["diagnosis_summary"] == "初步怀疑定时批处理任务死循环"
    # 未传的 title 必须保持原样
    assert body["title"] == "服务器CPU飙升"

    # 显式传 null 取消指派
    unassigned = client.patch(
        f"/api/v1/incidents/{incident['id']}",
        headers=eng_headers,
        json={"assigned_to": None},
    )
    assert unassigned.status_code == 200
    assert unassigned.json()["assigned_to"] is None


def test_update_incident_with_nonexistent_assignee_returns_404(
    client: TestClient,
    db_session: Session,
) -> None:
    """测试指派不存在的用户 UUID 时优雅返回 404，而不是触发外键 500 崩溃。"""
    _, eng_headers = _create_user_with_headers(
        db_session,
        email="bad-assign@corp.com",
        full_name="运维",
        role=UserRole.ENGINEER,
    )
    incident = client.post(
        "/api/v1/incidents",
        headers=eng_headers,
        json={"title": "内存告警", "description": "节点可用内存不足 5%"},
    ).json()

    resp = client.patch(
        f"/api/v1/incidents/{incident['id']}",
        headers=eng_headers,
        json={"assigned_to": str(uuid.uuid4())},
    )
    assert resp.status_code == 404
    assert resp.json() == {"detail": "指派的目标用户不存在"}


def test_update_incident_with_null_status_returns_400(
    client: TestClient,
    db_session: Session,
) -> None:
    """测试显式将必填字段 status 置空时返回 400。"""
    _, eng_headers = _create_user_with_headers(
        db_session,
        email="null-status@corp.com",
        full_name="运维",
        role=UserRole.ENGINEER,
    )
    incident = client.post(
        "/api/v1/incidents",
        headers=eng_headers,
        json={"title": "网络抖动", "description": "机房出口丢包率达到 15%"},
    ).json()

    resp = client.patch(
        f"/api/v1/incidents/{incident['id']}",
        headers=eng_headers,
        json={"status": None},
    )
    assert resp.status_code == 400


def test_only_admin_can_delete_incident(
    client: TestClient,
    db_session: Session,
) -> None:
    """测试删除故障仅限 admin（员工与工程师返回 403，管理员返回 204）。"""
    _, emp_headers = _create_user_with_headers(
        db_session,
        email="del-emp@corp.com",
        full_name="员工",
        role=UserRole.EMPLOYEE,
    )
    _, eng_headers = _create_user_with_headers(
        db_session,
        email="del-eng@corp.com",
        full_name="运维",
        role=UserRole.ENGINEER,
    )
    _, admin_headers = _create_user_with_headers(
        db_session,
        email="del-admin@corp.com",
        full_name="管理员",
        role=UserRole.ADMIN,
    )
    incident = client.post(
        "/api/v1/incidents",
        headers=emp_headers,
        json={
            "title": "误提交测试单",
            "description": "这是一条需要管理员清理的测试故障",
        },
    ).json()

    assert (
        client.delete(
            f"/api/v1/incidents/{incident['id']}", headers=emp_headers
        ).status_code
        == 403
    )
    assert (
        client.delete(
            f"/api/v1/incidents/{incident['id']}", headers=eng_headers
        ).status_code
        == 403
    )

    del_resp = client.delete(
        f"/api/v1/incidents/{incident['id']}", headers=admin_headers
    )
    assert del_resp.status_code == 204

    # 删除后再次查询应返回 404
    after = client.get(f"/api/v1/incidents/{incident['id']}", headers=admin_headers)
    assert after.status_code == 404


def test_get_and_update_nonexistent_incident_returns_404(
    client: TestClient,
    db_session: Session,
) -> None:
    """测试查询或修改不存在的故障 UUID 返回 404。"""
    _, eng_headers = _create_user_with_headers(
        db_session,
        email="missing-inc@corp.com",
        full_name="运维",
        role=UserRole.ENGINEER,
    )
    missing_id = uuid.uuid4()

    assert (
        client.get(f"/api/v1/incidents/{missing_id}", headers=eng_headers).status_code
        == 404
    )
    assert (
        client.patch(
            f"/api/v1/incidents/{missing_id}",
            headers=eng_headers,
            json={"status": "closed"},
        ).status_code
        == 404
    )
