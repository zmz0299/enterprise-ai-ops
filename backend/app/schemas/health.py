"""基础入口与健康检查接口的 Pydantic 响应模型。"""

from pydantic import BaseModel, Field


class RootResponse(BaseModel):
    """根路径接口返回的数据结构。"""

    message: str = Field(description="服务欢迎信息")
    service: str = Field(description="服务唯一标识名称")
    environment: str = Field(description="当前运行环境")
    docs: str = Field(description="交互式接口文档路径")


class HealthResponse(BaseModel):
    """健康检查接口返回的数据结构。"""

    status: str = Field(description="服务健康状态，正常为 ok")
    service: str = Field(description="服务唯一标识名称")


class DatabaseHealthResponse(BaseModel):
    """数据库连通性健康检查接口返回的数据结构。"""

    status: str = Field(description="整体就绪状态，正常为 ok")
    service: str = Field(description="服务唯一标识名称")
    database: str = Field(description="数据库连接状态，正常为 connected")
