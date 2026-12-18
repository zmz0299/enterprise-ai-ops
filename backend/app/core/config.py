"""应用统一配置管理模块。"""

from functools import lru_cache
from pathlib import Path
from typing import Literal

from pydantic_settings import BaseSettings, SettingsConfigDict

# 通过当前文件路径反向定位项目根目录下的 .env 文件，避免受终端启动目录影响
PROJECT_ROOT = Path(__file__).resolve().parents[3]
ENV_FILE_PATH = PROJECT_ROOT / ".env"


class Settings(BaseSettings):
    """全局应用配置类，自动从系统环境变量和 .env 文件加载并校验类型。"""

    # 应用展示名称，用于 OpenAPI 接口文档标题
    app_name: str = "Enterprise AI Operations & Incident Management Platform"
    # 当前运行环境，仅允许指定值，防止环境拼写错误
    app_env: Literal["development", "testing", "production"] = "development"
    # 服务标识名称，用于健康检查响应与后续日志标记
    service_name: str = "enterprise-ai-ops"
    # API v1 统一路由前缀
    api_v1_prefix: str = "/api/v1"
    # 是否开启调试模式
    debug: bool = False
    # PostgreSQL 数据库连接字符串，优先从 .env 的 DATABASE_URL 读取
    database_url: str = (
        "postgresql+psycopg://ops_user:ops_password@localhost:5432/enterprise_ai_ops"
    )
    # JWT 签名密钥（用于签发和校验“门禁卡”，严禁在生产环境使用默认值）
    jwt_secret_key: str = "dev-only-change-this-secret-key-at-least-32-chars"
    # JWT 签名算法
    jwt_algorithm: str = "HS256"
    # JWT 访问令牌有效期（单位：分钟）
    jwt_access_token_expire_minutes: int = 60

    # 允许跨域访问的前端地址列表（逗号分隔，避免 .env 写 JSON 数组出错）
    # 允许跨域访问的前端地址列表（同时兼容开发端口 5173 与 Docker 端口 3000）
    cors_origins: str = (
        "http://localhost:5173,http://127.0.0.1:5173,"
        "http://localhost:3000,http://127.0.0.1:3000"
    )

    # RAG 向量维度（必须与所选 Embedding 模型输出维度保持一致）
    embedding_dimension: int = 1536
    # 知识库上传文件的本地落盘目录（相对于 backend 目录）
    upload_dir: str = "uploads"
    # 允许上传的单文件最大大小（单位：MB）
    max_upload_size_mb: int = 10
    # 文本切片目标最大字符数
    rag_chunk_size: int = 500
    # 相邻两个文本切片之间的重叠字符数（防语义截断）
    rag_chunk_overlap: int = 50

    @property
    def cors_origin_list(self) -> list[str]:
        """将逗号分隔的跨域白名单字符串解析为地址列表。"""
        return [
            origin.strip() for origin in self.cors_origins.split(",") if origin.strip()
        ]

    model_config = SettingsConfigDict(
        env_file=ENV_FILE_PATH,
        env_file_encoding="utf-8",
        # 忽略 .env 中暂未在当前阶段声明的额外配置项，便于后续平滑扩展
        extra="ignore",
    )


@lru_cache
def get_settings() -> Settings:
    """获取缓存后的全局配置实例，避免每次请求重复读取和解析环境变量。"""
    return Settings()
