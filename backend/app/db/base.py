"""SQLAlchemy 2.0 ORM 模型基类定义。"""

from sqlalchemy.orm import DeclarativeBase


class Base(DeclarativeBase):
    """所有业务数据库表模型的统一父类，供 SQLAlchemy 与 Alembic 收集表结构元数据。"""
