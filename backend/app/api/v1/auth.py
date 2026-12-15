"""API v1 用户认证路由模块（注册、登录与当前用户信息）。"""

from fastapi import APIRouter, Depends, status
from sqlalchemy.orm import Session

from app.api.deps import get_current_user
from app.db.session import get_db
from app.models.user import User
from app.schemas.auth import (
    TokenResponse,
    UserLoginRequest,
    UserRegisterRequest,
    UserResponse,
)
from app.services.auth_service import AuthService

router = APIRouter(prefix="/auth", tags=["用户认证"])
auth_service = AuthService()


@router.post(
    "/register",
    response_model=UserResponse,
    status_code=status.HTTP_201_CREATED,
    summary="用户注册",
)
def register(
    payload: UserRegisterRequest,
    db: Session = Depends(get_db),
) -> User:
    """注册普通员工账号，返回脱敏后的用户信息（不含密码哈希）。"""
    return auth_service.register_user(db, payload)


@router.post(
    "/login",
    response_model=TokenResponse,
    summary="用户登录",
)
def login(
    payload: UserLoginRequest,
    db: Session = Depends(get_db),
) -> TokenResponse:
    """校验邮箱与密码，成功后签发 JWT 访问令牌。"""
    return auth_service.login_user(db, payload)


@router.get(
    "/me",
    response_model=UserResponse,
    summary="获取当前登录用户信息",
)
def read_current_user(
    current_user: User = Depends(get_current_user),
) -> User:
    """凭有效 JWT 令牌返回当前登录用户的资料。"""
    return current_user
