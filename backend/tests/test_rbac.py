"""RBAC 角色权限控制与管理员用户管理接口的自动化测试。"""

import uuid
from collections.abc import Generator

import pytest
from fastapi import HTTPException
from fastapi.testclient import TestClient
from sqlalchemy.orm import Session

from app.api.deps import require_roles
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
    password: str = "StrongPassword123!",
) -> tuple[User, dict[str, str]]:
    """辅助函数：创建指定角色的测试用户并生成对应的 Bearer 请求头。"""
    user = user_repo.create(
        db,
        email=email,
        password_hash=hash_password(password),
        full_name=full_name,
        role=role,
    )
    token = create_access_token(subject=str(user.id), role=user.role)
    return user, {"Authorization": f"Bearer {token}"}


def test_list_users_without_token_returns_401(client: TestClient) -> None:
    """测试未登录访问管理员接口时，先被身份认证拦下并返回 401。"""
    response = client.get("/api/v1/users")
    assert response.status_code == 401


def test_list_users_forbidden_for_employee_and_engineer(
    client: TestClient,
    db_session: Session,
) -> None:
    """测试普通员工与运维工程师访问仅限管理员的用户列表接口均返回 403。"""
    _, emp_headers = _create_user_with_headers(
        db_session,
        email="emp@corp.com",
        full_name="普通员工",
        role=UserRole.EMPLOYEE,
    )
    _, eng_headers = _create_user_with_headers(
        db_session,
        email="eng@corp.com",
        full_name="运维工程师",
        role=UserRole.ENGINEER,
    )

    assert client.get("/api/v1/users", headers=emp_headers).status_code == 403
    assert client.get("/api/v1/users", headers=eng_headers).status_code == 403


def test_list_users_allowed_for_admin(
    client: TestClient,
    db_session: Session,
) -> None:
    """测试管理员可以正常查看所有用户列表，且返回体不包含 password_hash。"""
    _create_user_with_headers(
        db_session,
        email="member@corp.com",
        full_name="普通成员",
        role=UserRole.EMPLOYEE,
    )
    _, admin_headers = _create_user_with_headers(
        db_session,
        email="admin@corp.com",
        full_name="系统管理员",
        role=UserRole.ADMIN,
    )

    response = client.get("/api/v1/users", headers=admin_headers)
    assert response.status_code == 200
    users = response.json()
    emails = {item["email"] for item in users}
    assert {"member@corp.com", "admin@corp.com"}.issubset(emails)
    for item in users:
        assert "password_hash" not in item


def test_admin_can_update_user_role(
    client: TestClient,
    db_session: Session,
) -> None:
    """测试管理员可以将普通员工提升为运维工程师。"""
    employee, _ = _create_user_with_headers(
        db_session,
        email="promote@corp.com",
        full_name="待晋升员工",
        role=UserRole.EMPLOYEE,
    )
    _, admin_headers = _create_user_with_headers(
        db_session,
        email="boss@corp.com",
        full_name="超级管理员",
        role=UserRole.ADMIN,
    )

    response = client.patch(
        f"/api/v1/users/{employee.id}/role",
        headers=admin_headers,
        json={"role": "engineer"},
    )
    assert response.status_code == 200
    assert response.json()["role"] == "engineer"


def test_non_admin_cannot_update_user_role(
    client: TestClient,
    db_session: Session,
) -> None:
    """测试非管理员尝试修改他人角色时返回 403。"""
    target, _ = _create_user_with_headers(
        db_session,
        email="target@corp.com",
        full_name="目标用户",
        role=UserRole.EMPLOYEE,
    )
    _, eng_headers = _create_user_with_headers(
        db_session,
        email="ops@corp.com",
        full_name="运维人员",
        role=UserRole.ENGINEER,
    )

    response = client.patch(
        f"/api/v1/users/{target.id}/role",
        headers=eng_headers,
        json={"role": "admin"},
    )
    assert response.status_code == 403


def test_admin_cannot_modify_own_role_returns_400(
    client: TestClient,
    db_session: Session,
) -> None:
    """测试防自锁规则：管理员不能修改自己的角色。"""
    admin, admin_headers = _create_user_with_headers(
        db_session,
        email="self-admin@corp.com",
        full_name="自改测试管理员",
        role=UserRole.ADMIN,
    )

    response = client.patch(
        f"/api/v1/users/{admin.id}/role",
        headers=admin_headers,
        json={"role": "employee"},
    )
    assert response.status_code == 400
    assert response.json() == {"detail": "不能修改当前登录管理员自身的角色"}


def test_admin_deactivate_user_blocks_login_and_existing_token(
    client: TestClient,
    db_session: Session,
) -> None:
    """测试管理员停用账号后，该用户的旧 JWT 令牌与重新登录均立刻返回 403。"""
    employee, emp_headers = _create_user_with_headers(
        db_session,
        email="leave@corp.com",
        full_name="即将离职员工",
        role=UserRole.EMPLOYEE,
        password="LeavePassword123!",
    )
    _, admin_headers = _create_user_with_headers(
        db_session,
        email="hr-admin@corp.com",
        full_name="管理员",
        role=UserRole.ADMIN,
    )

    # 停用前旧令牌可正常访问 /me
    assert client.get("/api/v1/auth/me", headers=emp_headers).status_code == 200

    # 管理员执行停用
    deactivate_resp = client.patch(
        f"/api/v1/users/{employee.id}/status",
        headers=admin_headers,
        json={"is_active": False},
    )
    assert deactivate_resp.status_code == 200
    assert deactivate_resp.json()["is_active"] is False

    # 停用后：旧门禁卡刷 /me 立刻失效返回 403
    me_after = client.get("/api/v1/auth/me", headers=emp_headers)
    assert me_after.status_code == 403
    assert me_after.json() == {"detail": "该账号已被停用"}

    # 停用后：尝试重新登录同样被拒绝返回 403
    login_after = client.post(
        "/api/v1/auth/login",
        json={"email": "leave@corp.com", "password": "LeavePassword123!"},
    )
    assert login_after.status_code == 403
    assert login_after.json() == {"detail": "该账号已被停用"}


def test_admin_cannot_deactivate_self_returns_400(
    client: TestClient,
    db_session: Session,
) -> None:
    """测试防自锁规则：管理员不能停用自己的账号。"""
    admin, admin_headers = _create_user_with_headers(
        db_session,
        email="self-stop@corp.com",
        full_name="管理员",
        role=UserRole.ADMIN,
    )

    response = client.patch(
        f"/api/v1/users/{admin.id}/status",
        headers=admin_headers,
        json={"is_active": False},
    )
    assert response.status_code == 400
    assert response.json() == {"detail": "不能停用当前登录管理员自身的账号"}


def test_update_nonexistent_user_returns_404(
    client: TestClient,
    db_session: Session,
) -> None:
    """测试修改不存在的 UUID 用户时返回 404。"""
    _, admin_headers = _create_user_with_headers(
        db_session,
        email="notfound-admin@corp.com",
        full_name="管理员",
        role=UserRole.ADMIN,
    )

    missing_id = uuid.uuid4()
    response = client.patch(
        f"/api/v1/users/{missing_id}/role",
        headers=admin_headers,
        json={"role": "engineer"},
    )
    assert response.status_code == 404
    assert response.json() == {"detail": "目标用户不存在"}


def test_require_roles_supports_multiple_roles(db_session: Session) -> None:
    """测试通用 RBAC 依赖工厂支持同时配置多个允许角色（如 engineer 与 admin）。"""
    checker = require_roles(UserRole.ENGINEER, UserRole.ADMIN)

    employee, _ = _create_user_with_headers(
        db_session,
        email="multi-emp@corp.com",
        full_name="员工",
        role=UserRole.EMPLOYEE,
    )
    engineer, _ = _create_user_with_headers(
        db_session,
        email="multi-eng@corp.com",
        full_name="工程师",
        role=UserRole.ENGINEER,
    )
    admin, _ = _create_user_with_headers(
        db_session,
        email="multi-admin@corp.com",
        full_name="管理员",
        role=UserRole.ADMIN,
    )

    assert checker(current_user=engineer).id == engineer.id
    assert checker(current_user=admin).id == admin.id
    with pytest.raises(HTTPException) as exc_info:
        checker(current_user=employee)
    assert exc_info.value.status_code == 403
