"""用户数据库 ORM 模型定义。"""

import uuid
from datetime import datetime
from enum import StrEnum

from sqlalchemy import Boolean, DateTime, String, Uuid, func
from sqlalchemy.orm import Mapped, mapped_column

from app.db.base import Base


class UserRole(StrEnum):
    """系统预定义的三种用户角色枚举。"""

    EMPLOYEE = "employee"  # 普通员工：提交与查看自己的故障
    ENGINEER = "engineer"  # 运维工程师：查看所有故障、审批与工单管理
    ADMIN = "admin"  # 系统管理员：用户、知识库与系统配置管理


class User(Base):
    """对应 PostgreSQL 中的 users 用户表。"""

    __tablename__ = "users"

    # UUID 主键，由 Python 端自动生成全局唯一标识
    id: Mapped[uuid.UUID] = mapped_column(
        Uuid,
        primary_key=True,
        default=uuid.uuid4,
    )
    # 登录邮箱：必填、全局唯一且建立索引，加速登录查询
    email: Mapped[str] = mapped_column(
        String(255),
        unique=True,
        index=True,
        nullable=False,
    )
    # 经 Argon2 不可逆哈希后的密码密文（严禁存明文密码）
    password_hash: Mapped[str] = mapped_column(
        String(255),
        nullable=False,
    )
    # 用户显示姓名
    full_name: Mapped[str] = mapped_column(
        String(100),
        nullable=False,
    )
    # 用户角色，默认普通员工 employee
    role: Mapped[str] = mapped_column(
        String(32),
        nullable=False,
        default=UserRole.EMPLOYEE.value,
    )
    # 账号是否启用，可用于停用离职账号而不删除历史记录
    is_active: Mapped[bool] = mapped_column(
        Boolean,
        nullable=False,
        default=True,
    )
    # 创建时间（带时区），由数据库服务端自动填充当前时间
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True),
        nullable=False,
        server_default=func.now(),
    )
