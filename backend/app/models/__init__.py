"""数据库 ORM 模型统一导出包（供 Alembic 自动发现所有表结构）。"""

from app.models.user import User, UserRole

__all__ = ["User", "UserRole"]
