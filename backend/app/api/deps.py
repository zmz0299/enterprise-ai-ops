"""FastAPI 公共路由依赖模块（JWT 身份认证与 RBAC 角色权限控制）。"""

import uuid
from collections.abc import Callable

from fastapi import Depends, HTTPException, status
from fastapi.security import HTTPAuthorizationCredentials, HTTPBearer
from jwt import InvalidTokenError
from sqlalchemy.orm import Session

from app.core.security import decode_access_token
from app.db.session import get_db
from app.models.user import User, UserRole
from app.repositories.user_repository import UserRepository

# 读取请求头中的 Authorization: Bearer <token>
# auto_error=False 允许我们统一返回规范的 401 状态码和中文提示
bearer_scheme = HTTPBearer(auto_error=False)
user_repo = UserRepository()


def get_current_user(
    credentials: HTTPAuthorizationCredentials | None = Depends(bearer_scheme),
    db: Session = Depends(get_db),
) -> User:
    """校验请求头中的 JWT 令牌并从数据库加载当前有效用户。"""
    unauthorized_error = HTTPException(
        status_code=status.HTTP_401_UNAUTHORIZED,
        detail="未提供有效的身份认证令牌",
        headers={"WWW-Authenticate": "Bearer"},
    )

    if credentials is None or credentials.scheme.lower() != "bearer":
        raise unauthorized_error

    try:
        payload = decode_access_token(credentials.credentials)
        subject = payload.get("sub")
        if not isinstance(subject, str):
            raise unauthorized_error
        user_id = uuid.UUID(subject)
    except (InvalidTokenError, ValueError) as exc:
        raise unauthorized_error from exc

    user = user_repo.get_by_id(db, user_id)
    if user is None:
        raise unauthorized_error

    if not user.is_active:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="该账号已被停用",
        )

    return user


def require_roles(*allowed_roles: UserRole) -> Callable[..., User]:
    """RBAC 权限依赖工厂：生成仅放行指定角色集合的 FastAPI 依赖函数。"""
    # 提前将允许的角色值转为集合，提升每次请求校验的查询效率
    allowed_role_values = {role.value for role in allowed_roles}

    def role_checker(
        current_user: User = Depends(get_current_user),
    ) -> User:
        """先通过 get_current_user 验证身份，再校验当前用户角色是否在白名单内。"""
        if current_user.role not in allowed_role_values:
            raise HTTPException(
                status_code=status.HTTP_403_FORBIDDEN,
                detail="当前角色权限不足，无法执行该操作",
            )
        return current_user

    return role_checker
