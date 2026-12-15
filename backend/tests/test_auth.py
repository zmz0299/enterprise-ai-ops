"""用户注册、登录与 JWT 鉴权接口的自动化测试。"""

from collections.abc import Generator
from datetime import timedelta

import pytest
from fastapi.testclient import TestClient
from sqlalchemy.orm import Session

from app.core.security import create_access_token
from app.db.session import engine, get_db
from app.main import app


@pytest.fixture()
def client() -> Generator[TestClient, None, None]:
    """提供带事务回滚隔离的测试客户端，测试结束自动撤销数据库写入。"""
    connection = engine.connect()
    transaction = connection.begin()
    # 使用 Savepoint 模式：业务代码执行 commit() 只提交内部保存点，
    # 最终由外层 transaction.rollback() 彻底还原数据库状态
    session = Session(
        bind=connection,
        join_transaction_mode="create_savepoint",
    )

    def override_get_db() -> Generator[Session, None, None]:
        yield session

    app.dependency_overrides[get_db] = override_get_db
    try:
        yield TestClient(app)
    finally:
        app.dependency_overrides.clear()
        session.close()
        transaction.rollback()
        connection.close()


def test_register_user_success(client: TestClient) -> None:
    """测试正常注册返回 201、邮箱自动转小写、默认角色为 employee 且不泄露密码哈希。"""
    response = client.post(
        "/api/v1/auth/register",
        json={
            "email": "Alice@Corp.com",
            "password": "StrongPassword123!",
            "full_name": "Alice Zhang",
        },
    )

    assert response.status_code == 201
    data = response.json()
    assert data["email"] == "alice@corp.com"
    assert data["full_name"] == "Alice Zhang"
    assert data["role"] == "employee"
    assert data["is_active"] is True
    assert "id" in data
    assert "created_at" in data
    # 关键安全断言：出口筛子绝不能把密码或密码哈希返回给前端
    assert "password" not in data
    assert "password_hash" not in data


def test_register_duplicate_email_returns_409(client: TestClient) -> None:
    """测试同一邮箱（忽略大小写）重复注册时返回 409 冲突。"""
    payload = {
        "email": "bob@corp.com",
        "password": "StrongPassword123!",
        "full_name": "Bob Li",
    }
    first = client.post("/api/v1/auth/register", json=payload)
    assert first.status_code == 201

    second = client.post(
        "/api/v1/auth/register",
        json={**payload, "email": "BOB@corp.com"},
    )
    assert second.status_code == 409
    assert second.json() == {"detail": "该邮箱已被注册"}


def test_register_invalid_payload_returns_422(client: TestClient) -> None:
    """测试非法邮箱格式或密码少于 8 位时，被 Pydantic 拦截并返回 422。"""
    response = client.post(
        "/api/v1/auth/register",
        json={
            "email": "not-an-email",
            "password": "123",
            "full_name": "Invalid User",
        },
    )

    assert response.status_code == 422


def test_login_success_and_get_me(client: TestClient) -> None:
    """测试注册 -> 登录换取 JWT -> 凭 JWT 访问 /me 的完整闭环。"""
    register_resp = client.post(
        "/api/v1/auth/register",
        json={
            "email": "carol@corp.com",
            "password": "StrongPassword123!",
            "full_name": "Carol Wang",
        },
    )
    assert register_resp.status_code == 201

    login_resp = client.post(
        "/api/v1/auth/login",
        json={
            "email": "carol@corp.com",
            "password": "StrongPassword123!",
        },
    )
    assert login_resp.status_code == 200
    token_data = login_resp.json()
    assert token_data["token_type"] == "bearer"
    access_token = token_data["access_token"]
    assert isinstance(access_token, str) and len(access_token) > 20

    # 携带 Bearer 门禁卡请求当前用户信息
    me_resp = client.get(
        "/api/v1/auth/me",
        headers={"Authorization": f"Bearer {access_token}"},
    )
    assert me_resp.status_code == 200
    me_data = me_resp.json()
    assert me_data["email"] == "carol@corp.com"
    assert me_data["full_name"] == "Carol Wang"
    assert me_data["role"] == "employee"
    assert "password_hash" not in me_data


def test_login_wrong_password_returns_401(client: TestClient) -> None:
    """测试密码错误时登录失败并返回 401。"""
    client.post(
        "/api/v1/auth/register",
        json={
            "email": "dave@corp.com",
            "password": "StrongPassword123!",
            "full_name": "Dave Chen",
        },
    )

    response = client.post(
        "/api/v1/auth/login",
        json={
            "email": "dave@corp.com",
            "password": "WrongPassword!",
        },
    )
    assert response.status_code == 401
    assert response.json() == {"detail": "邮箱或密码错误"}


def test_login_nonexistent_user_returns_401(client: TestClient) -> None:
    """测试未注册邮箱登录返回与密码错误一致的 401 提示（防枚举）。"""
    response = client.post(
        "/api/v1/auth/login",
        json={
            "email": "nobody@corp.com",
            "password": "StrongPassword123!",
        },
    )
    assert response.status_code == 401
    assert response.json() == {"detail": "邮箱或密码错误"}


def test_get_me_without_token_returns_401(client: TestClient) -> None:
    """测试未携带门禁卡访问 /me 返回 401。"""
    response = client.get("/api/v1/auth/me")

    assert response.status_code == 401


def test_get_me_with_invalid_token_returns_401(client: TestClient) -> None:
    """测试伪造的 JWT 令牌访问 /me 返回 401。"""
    response = client.get(
        "/api/v1/auth/me",
        headers={"Authorization": "Bearer this.is.fake.token"},
    )

    assert response.status_code == 401


def test_get_me_with_expired_token_returns_401(client: TestClient) -> None:
    """测试已过期的 JWT 令牌访问 /me 被拒绝并返回 401。"""
    register_resp = client.post(
        "/api/v1/auth/register",
        json={
            "email": "eve@corp.com",
            "password": "StrongPassword123!",
            "full_name": "Eve Lin",
        },
    )
    user_id = register_resp.json()["id"]

    # 刻意签发一张 1 秒前就已过期的门禁卡
    expired_token = create_access_token(
        subject=user_id,
        role="employee",
        expires_delta=timedelta(seconds=-1),
    )
    response = client.get(
        "/api/v1/auth/me",
        headers={"Authorization": f"Bearer {expired_token}"},
    )

    assert response.status_code == 401
