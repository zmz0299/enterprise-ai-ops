"""数据库引擎、会话工厂与 FastAPI 依赖注入模块。"""

from collections.abc import Generator

from sqlalchemy import create_engine
from sqlalchemy.orm import Session, sessionmaker

from app.core.config import get_settings

# 读取全局配置中的数据库连接地址
settings = get_settings()

# 创建全局数据库引擎（内置连接池）
# pool_pre_ping=True：每次借用连接前先探活，避免拿到数据库重启后失效的死连接
engine = create_engine(
    settings.database_url,
    pool_pre_ping=True,
    echo=settings.debug,
)

# 创建会话工厂：每个 HTTP 请求调用 SessionLocal() 生成独立的数据库会话
# autocommit=False / autoflush=False：由业务代码显式控制事务提交，避免意外写入
SessionLocal = sessionmaker(
    bind=engine,
    autocommit=False,
    autoflush=False,
)


def get_db() -> Generator[Session, None, None]:
    """FastAPI 依赖函数：为单次请求提供数据库会话，并在请求结束后确保关闭归还。"""
    db = SessionLocal()
    try:
        # 将会话交出给路由函数使用
        yield db
    finally:
        # 无论接口执行成功还是抛异常，都会归还连接到连接池，防止连接泄漏
        db.close()
