"""API v1 管理员用户与角色管理路由模块。"""

import uuid

from fastapi import APIRouter, Depends
from sqlalchemy.orm import Session

from app.api.deps import require_roles
from app.db.session import get_db
from app.models.user import User, UserRole
from app.schemas.auth import UserResponse
from app.schemas.user import UserRoleUpdateRequest, UserStatusUpdateRequest
from app.services.user_service import UserService

router = APIRouter(prefix="/users", tags=["用户管理（管理员）"])
user_service = UserService()

# 复用通用 RBAC 守卫：以下接口仅允许 admin 角色访问
require_admin = require_roles(UserRole.ADMIN)


@router.get(
    "",
    response_model=list[UserResponse],
    summary="获取用户列表",
)
def list_users(
    db: Session = Depends(get_db),
    _admin: User = Depends(require_admin),
) -> list[User]:
    """管理员查看系统中全部用户列表（不含密码哈希）。"""
    return user_service.list_users(db)


@router.patch(
    "/{user_id}/role",
    response_model=UserResponse,
    summary="修改用户角色",
)
def update_user_role(
    user_id: uuid.UUID,
    payload: UserRoleUpdateRequest,
    db: Session = Depends(get_db),
    current_admin: User = Depends(require_admin),
) -> User:
    """管理员修改指定用户的角色（employee / engineer / admin）。"""
    return user_service.update_user_role(
        db,
        operator=current_admin,
        target_user_id=user_id,
        new_role=payload.role,
    )


@router.patch(
    "/{user_id}/status",
    response_model=UserResponse,
    summary="启用或停用用户账号",
)
def update_user_status(
    user_id: uuid.UUID,
    payload: UserStatusUpdateRequest,
    db: Session = Depends(get_db),
    current_admin: User = Depends(require_admin),
) -> User:
    """管理员启用或停用指定用户账号；停用后该用户立即无法登录或刷卡。"""
    return user_service.update_user_status(
        db,
        operator=current_admin,
        target_user_id=user_id,
        is_active=payload.is_active,
    )
