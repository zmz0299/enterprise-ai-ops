"""管理员用户管理业务逻辑模块。"""

import uuid

from fastapi import HTTPException, status
from sqlalchemy.orm import Session

from app.models.user import User, UserRole
from app.repositories.user_repository import UserRepository


class UserService:
    """封装管理员管理用户列表、角色与账号状态的业务规则。"""

    def __init__(self, user_repo: UserRepository | None = None) -> None:
        """初始化用户仓储依赖。"""
        self.user_repo = user_repo or UserRepository()

    def list_users(self, db: Session) -> list[User]:
        """查询系统中全部用户列表。"""
        return self.user_repo.list_all(db)

    def update_user_role(
        self,
        db: Session,
        *,
        operator: User,
        target_user_id: uuid.UUID,
        new_role: UserRole,
    ) -> User:
        """修改目标用户角色，禁止管理员修改自身角色以防误锁死系统。"""
        if operator.id == target_user_id:
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail="不能修改当前登录管理员自身的角色",
            )

        target_user = self.user_repo.get_by_id(db, target_user_id)
        if target_user is None:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail="目标用户不存在",
            )

        return self.user_repo.update_role(db, target_user, new_role)

    def update_user_status(
        self,
        db: Session,
        *,
        operator: User,
        target_user_id: uuid.UUID,
        is_active: bool,
    ) -> User:
        """启用或停用目标用户账号，禁止管理员停用自身账号。"""
        if operator.id == target_user_id and not is_active:
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail="不能停用当前登录管理员自身的账号",
            )

        target_user = self.user_repo.get_by_id(db, target_user_id)
        if target_user is None:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail="目标用户不存在",
            )

        return self.user_repo.update_status(db, target_user, is_active)
