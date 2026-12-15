"""用户表（users）的数据访问仓储模块。"""

import uuid

from sqlalchemy import select
from sqlalchemy.orm import Session

from app.models.user import User, UserRole


class UserRepository:
    """封装 users 表的底层读写操作，不包含业务规则判断。"""

    def get_by_email(self, db: Session, email: str) -> User | None:
        """根据邮箱精确查询用户，不存在时返回 None。"""
        stmt = select(User).where(User.email == email)
        return db.execute(stmt).scalar_one_or_none()

    def get_by_id(self, db: Session, user_id: uuid.UUID) -> User | None:
        """根据 UUID 主键查询用户，不存在时返回 None。"""
        stmt = select(User).where(User.id == user_id)
        return db.execute(stmt).scalar_one_or_none()

    def create(
        self,
        db: Session,
        *,
        email: str,
        password_hash: str,
        full_name: str,
        role: UserRole = UserRole.EMPLOYEE,
    ) -> User:
        """向数据库写入一名新用户并提交事务。"""
        user = User(
            email=email,
            password_hash=password_hash,
            full_name=full_name,
            role=role.value,
        )
        db.add(user)
        db.commit()
        # 刷新对象以获取数据库服务端自动生成的 created_at 等字段
        db.refresh(user)
        return user
